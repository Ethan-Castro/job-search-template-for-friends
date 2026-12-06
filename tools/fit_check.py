"""Estimate whether a resume spec fits on one page (drafting aid only).

Uses the real font metrics from fonts/ and the same geometry as resume_lib.py,
so it shows roughly how many lines each paragraph wraps to. The final word is
tools/page_check.py, which renders the real .docx.

Usage: python tools/fit_check.py specs/<slug>.json
"""
import json
import re
import sys
from pathlib import Path

from fontTools.ttLib import TTFont

sys.path.insert(0, str(Path(__file__).resolve().parent))
from common import ROOT  # noqa: E402
from resume_lib import S, TEXT_W_IN  # noqa: E402

FONT_DIRS = [ROOT / "fonts", Path.home() / "Library" / "Fonts", Path.home() / ".local/share/fonts",
             Path.home() / ".fonts", Path("/Library/Fonts"), Path("/usr/share/fonts"), Path("C:/Windows/Fonts")]
_cache = {}


def _font_file(bold):
    want = S.get("font_files", {}).get("bold" if bold else "regular")
    if want:
        return ROOT / want
    stem = S["font"].replace(" ", "") + ("-Bold" if bold else "-Regular")
    for d in FONT_DIRS:
        for ext in (".ttf", ".otf"):
            hits = list(d.rglob(stem + ext)) if d.exists() else []
            if hits:
                return hits[0]
    raise SystemExit(f"Can't find font file {stem}.ttf. Put it in fonts/ or set style.font_files in profile/candidate.json.")


def _metrics(bold):
    if bold not in _cache:
        f = TTFont(str(_font_file(bold)))
        _cache[bold] = (f.getBestCmap(), f["hmtx"], f["head"].unitsPerEm)
    return _cache[bold]


def width(text, size=None, bold=False):
    size = size or S["body_pt"]
    cmap, hmtx, upm = _metrics(bold)
    w = 0
    for ch in text:
        g = cmap.get(ord(ch)) or cmap.get(ord("?"))
        w += hmtx[g][0]
    return w * size / upm


def lines_for(text, avail, size=None):
    """Greedy word wrap on mixed bold/regular text."""
    words = []
    for i, part in enumerate(re.split(r"\*\*", text)):
        for tok in re.split(r"(\s+)", part):
            if tok:
                words.append((tok, i % 2 == 1))
    lines, cur = 1, 0.0
    for tok, bold in words:
        w = width(tok, size, bold)
        if tok.isspace():
            cur += w
        elif cur + w > avail and cur > 0:
            lines, cur = lines + 1, w
        else:
            cur += w
    return lines


PT_LINE = S["line_pt"]
TEXT_W = TEXT_W_IN * 72
BULLET_W = TEXT_W - S["bullet_indent_in"] * 72
PAGE_H = 11 * 72 - (S["margins_in"]["top"] + S["margins_in"]["bottom"]) * 72
LIMIT = PAGE_H - 6  # safety margin


def estimate(spec):
    rows = []
    h = S["name_pt"] * 1.22 + PT_LINE + 2
    contact = " | ".join(i if isinstance(i, str) else i["text"] for i in spec["contact"])
    if width(contact, S["contact_pt"]) > TEXT_W:
        rows.append(("CONTACT LINE WRAPS", 2))
        h += PT_LINE
    for s in spec["sections"]:
        if not (s.get("entries") or s.get("lines") or s.get("text")):
            continue
        h += PT_LINE + 2.5  # heading + border
        if s["kind"] == "about":
            n = lines_for(s["text"], TEXT_W)
            rows.append(("About", n))
            h += n * PT_LINE
        elif s["kind"] == "education":
            for e in s["entries"]:
                h += 2 * PT_LINE
                for b in e.get("bullets", []):
                    h += lines_for(b, BULLET_W) * PT_LINE
        elif s["kind"] in ("experience", "projects"):
            for e in s["entries"]:
                h += PT_LINE * (1 + len(e.get("roles", [])))
                for b in e.get("bullets", []):
                    n = lines_for(b, BULLET_W)
                    rows.append((e["org"][:24] + " | " + b[:50], n))
                    h += n * PT_LINE
        elif s["kind"] == "skills":
            for line in s["lines"]:
                n = lines_for("**" + line["label"] + ":** " + line["items"], TEXT_W)
                rows.append(("Skills " + line["label"], n))
                h += n * PT_LINE
        elif s["kind"] == "list":
            for line in s["lines"]:
                h += lines_for(line, BULLET_W) * PT_LINE
    return h, rows


if __name__ == "__main__":
    spec = json.loads(Path(sys.argv[1]).read_text())
    h, rows = estimate(spec)
    for name, n in rows:
        print(f"{n}  {name}")
    print(f"height {h:.0f}pt of {LIMIT:.0f}pt -> {'OK' if h <= LIMIT else 'OVER'} (estimate; page_check.py is final)")
