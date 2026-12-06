"""Check every resume and write QA_report.md and questions_for_you.md.

Reads plans/, resumes/*.docx, resumes/pages.json and reviews/<slug>.json (the
accuracy and voice reviews the agent writes in Stage 6). Format checks open the
.docx itself, so nothing is taken on trust.

Review file shape (reviews/<slug>.json):
{"slug": "...", "role_id": 12, "fit_score": 7,
 "must_haves": [{"text": "...", "status": "covered|partial|missed", "evidence": "B004, B010"}],
 "accuracy_issues": ["..."], "voice_issues": ["..."],
 "questions": ["Have you used Tableau at work? Three postings ask for it."],
 "verdict": "pass" | "fix"}

Usage: python tools/qa.py
"""
import json
import sys
from collections import Counter
from pathlib import Path

from docx import Document
from docx.enum.text import WD_ALIGN_PARAGRAPH
from docx.oxml.ns import qn

sys.path.insert(0, str(Path(__file__).resolve().parent))
from common import ROOT, PAGES, load_json, load_profile, load_roles  # noqa: E402
from compose import run  # noqa: E402
from resume_lib import S  # noqa: E402


def docx_checks(path, profile):
    d = Document(str(path))
    paras = d.paragraphs
    out = {
        "name centered": bool(paras) and paras[0].alignment == WD_ALIGN_PARAGRAPH.CENTER
        and profile["name"]["last"].lower() in paras[0].text.lower(),
        "contact centered": len(paras) > 1 and paras[1].alignment == WD_ALIGN_PARAGRAPH.CENTER,
    }
    rels = [r.target_ref for r in d.part.rels.values() if r.reltype.endswith("/hyperlink")]
    for link in profile["contact"].get("links", []):
        if link.get("url"):
            out[f"{link['text']} link"] = link["url"] in rels
    fonts = set()
    for el in d.element.body.iter(qn("w:rFonts")):
        fonts.add(el.get(qn("w:ascii")))
    out["one font"] = fonts <= {S["font"]}
    return out


def main():
    profile = load_profile()
    roles = {r.get("slug"): r for r in load_roles()}
    pages = load_json(PAGES, {})
    rows, questions, fails = [], Counter(), 0
    for plan in sorted((ROOT / "plans").glob("*.plan.json")):
        pj = json.loads(plan.read_text())
        slug = pj["slug"]
        res = run(plan, check_only=True)
        docx = ROOT / "resumes" / f"{slug}.docx"
        checks = docx_checks(docx, profile) if docx.exists() else {"docx exists": False}
        pg = (pages.get(slug) or {}).get("pages")
        rv = load_json(ROOT / "reviews" / f"{slug}.json", {})
        for q in rv.get("questions", []):
            questions[q.strip()] += 1
        problems = res["errors"] + res["lint"] + [k for k, v in checks.items() if not v]
        if not pg or pg > profile.get("rules", {}).get("max_pages", 1):
            problems.append(f"pages={pg}")
        if not rv and pj.get("role_id") is not None:
            problems.append("no review yet")
        elif rv and rv.get("verdict") != "pass":
            problems.append("review says fix: " + "; ".join(rv.get("accuracy_issues", []) + rv.get("voice_issues", []))[:200])
        fails += bool(problems)
        mh = rv.get("must_haves", [])
        cov = f"{sum(m.get('status') == 'covered' for m in mh)}/{len(mh)}" if mh else ""
        role = roles.get(slug, {})
        rows.append((role.get("id", ""), role.get("company", ""), role.get("role", slug), rv.get("fit_score", ""), cov,
                     "OK" if not problems else "; ".join(problems)))

    L = ["# QA report", "", f"{len(rows)} resumes, {len(rows) - fails} pass every check, {fails} need attention.", "",
         "Checks: plan composes with no errors, voice lint, page limit in a real render, name and contact centered,",
         "links work, one font, and an accuracy + voice review in reviews/ that says pass.", "",
         "| # | Company | Role | Fit /10 | Must-haves covered | Result |", "|---|---|---|---|---|---|"]
    L += [f"| {a} | {b} | {c} | {d} | {e} | {f} |" for a, b, c, d, e, f in rows]
    (ROOT / "QA_report.md").write_text("\n".join(L) + "\n", encoding="utf-8")

    Q = ["# Questions for you", "", "Answering these can make many resumes stronger at once. Each one is something a",
         "posting asked for that your resume doesn't show yet. Nothing here goes on a resume until you confirm it.", ""]
    open_q = load_json(ROOT / "profile" / "open_questions.json", [])
    if open_q:
        Q += ["## From your resume", ""] + [f"- {q}" for q in open_q] + [""]
    if questions:
        Q += ["## From the postings (most common first)", ""] + [f"- ({n} resumes) {q}" for q, n in questions.most_common()]
    (ROOT / "questions_for_you.md").write_text("\n".join(Q) + "\n", encoding="utf-8")
    print(f"QA_report.md: {len(rows) - fails}/{len(rows)} pass. questions_for_you.md: {len(questions) + len(open_q)} questions")
    sys.exit(1 if fails else 0)


if __name__ == "__main__":
    main()
