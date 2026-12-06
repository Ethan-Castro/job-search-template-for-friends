"""Compose one tailored resume from a plan + the judged ledger.

Plans never contain resume text. They pick ledger IDs; this script turns them
into a spec (specs/<slug>.json), lints it, estimates the page fit and builds
resumes/<slug>.docx.

Usage:
  python tools/compose.py plans/<slug>.plan.json            # build + check
  python tools/compose.py plans/<slug>.plan.json --check    # check only, no .docx

Plan format:
{
  "slug": "Jane_Doe_Acme_Data_Analyst",
  "role_id": 12,                         # id from jobs/roles.json (or null for the base resume)
  "headline": "H001",                    # or null for no headline on the contact line
  "about": "A003",                       # or null for no About section
  "entries": {"acme": ["B004", "B001"], "school_lab": ["B020"]},   # entry key -> ordered bullet ids
  "skills": [{"label": "L001", "terms": ["T001", "T004"]}]
}
Entries marked "required": true in profile/candidate.json must always appear.
"""
import json
import re
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
from common import ROOT, USABLE, load_ledger, load_profile, save_json  # noqa: E402
from resume_lib import build, plain_text  # noqa: E402
from fit_check import estimate, LIMIT  # noqa: E402

DEFAULT_RULES = {
    "banned_chars": ["—"],
    "no_colons_in_bullets": True,
    "no_contrast_phrasing": True,
    "hide_graduation_year": False,
    "banned_phrases": [],
    "skills_lines": [2, 4],
    "max_pages": 1,
}
DEFAULT_ORDER = ["About", "Education", "Experience", "Projects", "Skills"]


def rules(profile):
    return {**DEFAULT_RULES, **profile.get("rules", {})}


def compose(plan, ledger, profile):
    errors = []
    R = rules(profile)

    def get(i, kind):
        it = ledger.get(i)
        if not it:
            errors.append(f"unknown ledger id {i}")
        elif it["kind"] != kind:
            errors.append(f"{i} is a {it['kind']}, not a {kind}")
        elif it.get("final") not in USABLE:
            errors.append(f"{i} was ruled '{it.get('final')}' and can't be used")
        else:
            return it
        return None

    c = profile["contact"]
    contact = []
    if plan.get("headline"):
        h = get(plan["headline"], "headline")
        if h:
            contact.append(h["text"])
    if c.get("location"):
        contact.append(c["location"])
    if c.get("email"):
        contact.append({"text": c["email"], "url": "mailto:" + c["email"]})
    if c.get("phone"):
        contact.append(c["phone"])
    for link in c.get("links", []):
        if link.get("url"):
            contact.append({"text": link["text"], "url": link["url"]})

    sections = {}
    if plan.get("about"):
        a = get(plan["about"], "about")
        if a:
            sections["About"] = {"kind": "about", "title": "About", "text": a["text"]}

    edu = []
    for e in profile.get("education", []):
        date = e.get("date", "")
        if R["hide_graduation_year"]:
            date = ""
        edu.append({"school": e["school"], "place": e.get("place", ""), "degree": e["degree"], "date": date,
                    "bullets": e.get("bullets", [])})
    if edu:
        sections["Education"] = {"kind": "education", "title": "Education", "entries": edu}

    ents = plan.get("entries", {})
    known = {e["key"] for e in profile.get("experience", []) + profile.get("projects", [])}
    for k in ents:
        if k not in known:
            errors.append(f"plan uses entry '{k}', which isn't in profile/candidate.json")
    for e in profile.get("experience", []) + profile.get("projects", []):
        if e.get("required") and e["key"] not in ents:
            errors.append(f"entry '{e['key']}' is required and can't be dropped")

    def bullets_for(key):
        out, groups = [], set()
        for bid in ents.get(key, []):
            it = get(bid, "bullet")
            if not it:
                continue
            if it["org"] != key:
                errors.append(f"{bid} belongs to {it['org']}, not {key}")
                continue
            fg = set(it.get("fact_groups", []))
            if fg & groups:
                errors.append(f"{bid} repeats fact group(s) {sorted(fg & groups)} already used in {key}")
                continue
            groups |= fg
            out.append(it["text"])
        if key in ents and not out:
            errors.append(f"{key} is listed with no bullets")
        return out

    for sec, kind in (("experience", "Experience"), ("projects", "Projects")):
        rows = []
        for e in profile.get(sec, []):
            if e["key"] in ents:
                rows.append({"org": e["org"], "place": e.get("place", ""),
                             "roles": [{"title": r["title"], "dates": r.get("dates", "")} for r in e.get("roles", [])],
                             "bullets": bullets_for(e["key"])})
        if rows:
            sections[kind] = {"kind": sec, "title": kind, "entries": rows}

    lines, used = [], set()
    for line in plan.get("skills", []):
        lab = get(line["label"], "skill_label")
        terms = []
        for t in line["terms"]:
            it = get(t, "skill_term")
            if it and it["text"].lower() not in used:
                used.add(it["text"].lower())
                terms.append(it["text"])
        if lab and terms:
            lines.append({"label": lab["text"], "items": ", ".join(terms)})
    lo, hi = R["skills_lines"]
    if lines and not (lo <= len(lines) <= hi):
        errors.append(f"skills needs {lo}-{hi} lines, got {len(lines)}")
    if lines:
        sections["Skills"] = {"kind": "skills", "title": "Skills", "lines": lines}

    for extra in profile.get("extra_sections", []):
        if extra.get("lines"):
            sections[extra["title"]] = {"kind": "list", "title": extra["title"], "lines": extra["lines"]}

    order = profile.get("section_order", DEFAULT_ORDER)
    for t in sections:
        if t not in order:
            order = order + [t]
    spec = {"name": [profile["name"]["first"], profile["name"]["last"]], "contact": contact,
            "sections": [sections[t] for t in order if t in sections]}
    return spec, errors


def lint(spec, profile):
    R = rules(profile)
    problems = []
    text = plain_text(spec)
    for ch in R["banned_chars"]:
        if ch in text:
            problems.append(f"contains banned character {ch!r}")
    if R["no_contrast_phrasing"] and (re.search(r"\bit'?s not\b[^.]*,\s*it'?s\b", text, re.I)
                                      or re.search(r"\bnot (just|only|merely)\b", text, re.I)):
        problems.append("uses 'it's not X, it's Y' or 'not just' phrasing")
    for phrase in R["banned_phrases"]:
        if phrase.lower() in text.lower():
            problems.append(f"contains banned phrase '{phrase}'")
    for s in spec["sections"]:
        for e in s.get("entries", []) or []:
            for b in e.get("bullets", []):
                if R["no_colons_in_bullets"] and ":" in b.replace("**", ""):
                    problems.append(f"colon in bullet: {b[:60]}")
                if b.count("**") % 2:
                    problems.append(f"unbalanced ** in bullet: {b[:60]}")
    return problems


def run(plan_path, check_only=False):
    profile = load_profile()
    plan = json.loads(Path(plan_path).read_text())
    spec, errors = compose(plan, load_ledger(), profile)
    problems = lint(spec, profile)
    h, rows = estimate(spec)
    out = {"slug": plan["slug"], "errors": errors, "lint": problems, "est_height_pt": round(h),
           "est_limit_pt": round(LIMIT), "est_fits": h <= LIMIT, "lines": rows}
    save_json(ROOT / "specs" / f"{plan['slug']}.json", spec)
    if not check_only and not errors:
        docx = ROOT / "resumes" / f"{plan['slug']}.docx"
        build(spec, docx)
        out["docx"] = str(docx.relative_to(ROOT))
    return out


if __name__ == "__main__":
    print(json.dumps(run(sys.argv[1], "--check" in sys.argv), indent=1, ensure_ascii=False))
