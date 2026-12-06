"""Build a one-page resume .docx from a JSON spec.

A spec is the exact text of one resume (compose.py writes it). Layout comes from
profile/candidate.json "style", so every resume shares the same fonts, margins
and spacing. Text inside **double stars** is bold.

Usage: python tools/resume_lib.py specs/<slug>.json resumes/<slug>.docx
"""
import json
import re
import sys
from pathlib import Path

from docx import Document
from docx.enum.text import WD_ALIGN_PARAGRAPH, WD_TAB_ALIGNMENT
from docx.oxml import OxmlElement
from docx.oxml.ns import qn
from docx.shared import Pt, Inches, RGBColor

sys.path.insert(0, str(Path(__file__).resolve().parent))
from common import load_json, PROFILE  # noqa: E402

DEFAULT_STYLE = {
    "font": "Source Sans Pro",
    "body_pt": 11,
    "contact_pt": 10.1,
    "name_pt": 18,
    "line_pt": 13.9,
    "margins_in": {"top": 0.5, "bottom": 0.4, "left": 0.5, "right": 0.46},
    "bullet_indent_in": 0.21,
}


def style():
    prof = load_json(PROFILE, {}) or {}
    s = dict(DEFAULT_STYLE)
    s.update(prof.get("style", {}))
    s["margins_in"] = {**DEFAULT_STYLE["margins_in"], **prof.get("style", {}).get("margins_in", {})}
    return s


S = style()
TEXT_W_IN = 8.5 - S["margins_in"]["left"] - S["margins_in"]["right"]


def _font(run, size=None, bold=False, italic=False):
    font = S["font"]
    run.font.name = font
    rpr = run._element.get_or_add_rPr()
    rfonts = rpr.find(qn("w:rFonts"))
    if rfonts is None:
        rfonts = OxmlElement("w:rFonts")
        rpr.insert(0, rfonts)
    for a in ("w:ascii", "w:hAnsi", "w:cs", "w:eastAsia"):
        rfonts.set(qn(a), font)
    run.font.size = Pt(size or S["body_pt"])
    run.font.bold = bold
    run.font.italic = italic
    run.font.color.rgb = RGBColor(0, 0, 0)
    return run


def _para(doc, align=None, before=0, after=0, left=None, hanging=None):
    p = doc.add_paragraph()
    pf = p.paragraph_format
    pf.space_before = Pt(before)
    pf.space_after = Pt(after)
    pf.line_spacing = Pt(S["line_pt"])
    if align is not None:
        p.alignment = align
    if left is not None:
        pf.left_indent = left
    if hanging is not None:
        pf.first_line_indent = -hanging
    return p


def _rich(p, text, size=None, italic=False):
    for i, part in enumerate(re.split(r"\*\*", text)):
        if part:
            _font(p.add_run(part), size=size, bold=(i % 2 == 1), italic=italic)


def _bottom_border(p):
    ppr = p._p.get_or_add_pPr()
    bdr = OxmlElement("w:pBdr")
    b = OxmlElement("w:bottom")
    for k, v in (("w:val", "single"), ("w:sz", "6"), ("w:space", "1"), ("w:color", "000000")):
        b.set(qn(k), v)
    bdr.append(b)
    ppr.append(bdr)


def _hyperlink(p, url, text):
    r_id = p.part.relate_to(url, "http://schemas.openxmlformats.org/officeDocument/2006/relationships/hyperlink", is_external=True)
    h = OxmlElement("w:hyperlink")
    h.set(qn("r:id"), r_id)
    r = OxmlElement("w:r")
    rpr = OxmlElement("w:rPr")
    rf = OxmlElement("w:rFonts")
    for a in ("w:ascii", "w:hAnsi", "w:cs", "w:eastAsia"):
        rf.set(qn(a), S["font"])
    rpr.append(rf)
    sz = OxmlElement("w:sz")
    sz.set(qn("w:val"), str(int(round(S["contact_pt"] * 2))))
    rpr.append(sz)
    color = OxmlElement("w:color")
    color.set(qn("w:val"), "000000")
    rpr.append(color)
    u = OxmlElement("w:u")
    u.set(qn("w:val"), "single")
    rpr.append(u)
    r.append(rpr)
    t = OxmlElement("w:t")
    t.text = text
    t.set(qn("xml:space"), "preserve")
    r.append(t)
    h.append(r)
    p._p.append(h)


def _row(doc, left, right, left_bold=False, right_style="place"):
    """Left text with a right-aligned place or date on the same line."""
    p = _para(doc)
    p.paragraph_format.tab_stops.add_tab_stop(Inches(TEXT_W_IN), WD_TAB_ALIGNMENT.RIGHT)
    if left_bold:
        _font(p.add_run(left), bold=True)
    else:
        _rich(p, left)
    if right:
        p.add_run("\t")
        if right_style == "date" and " – " in right:
            a, b = right.split(" – ", 1)
            _font(p.add_run(a + " – "), italic=True)
            _font(p.add_run(b), bold=True, italic=True)
        elif right_style == "date":
            _font(p.add_run(right), bold=True, italic=True)
        else:
            _font(p.add_run(right))
    return p


def _heading(doc, title):
    p = _para(doc, after=1)
    _font(p.add_run(title), bold=True)
    _bottom_border(p)


def _bullet(doc, text):
    ind = Inches(S["bullet_indent_in"])
    p = _para(doc, left=ind, hanging=Inches(S["bullet_indent_in"] / 2))
    p.paragraph_format.tab_stops.add_tab_stop(ind)
    _font(p.add_run("•\t"), size=S["contact_pt"])
    _rich(p, text)


def _setup(doc):
    s = doc.sections[0]
    m = S["margins_in"]
    s.page_width, s.page_height = Inches(8.5), Inches(11)
    s.top_margin, s.bottom_margin = Inches(m["top"]), Inches(m["bottom"])
    s.left_margin, s.right_margin = Inches(m["left"]), Inches(m["right"])
    s.header_distance = s.footer_distance = Inches(0.2)
    st = doc.styles["Normal"]
    st.font.name = S["font"]
    st.font.size = Pt(S["body_pt"])
    st.paragraph_format.space_after = Pt(0)
    st.paragraph_format.space_before = Pt(0)
    rpr = st.element.get_or_add_rPr()
    rf = rpr.find(qn("w:rFonts"))
    if rf is None:
        rf = OxmlElement("w:rFonts")
        rpr.insert(0, rf)
    for a in ("w:ascii", "w:hAnsi", "w:cs", "w:eastAsia"):
        rf.set(qn(a), S["font"])


def build(spec, out_path):
    doc = Document()
    body = doc.element.body
    for el in list(body):
        if el.tag != qn("w:sectPr"):
            body.remove(el)
    _setup(doc)

    # Name, centered: first name regular, last name bold
    p = _para(doc, align=WD_ALIGN_PARAGRAPH.CENTER)
    p.paragraph_format.line_spacing = Pt(S["name_pt"] * 1.22)
    first, last = spec["name"]
    _font(p.add_run(first + " "), size=S["name_pt"])
    _font(p.add_run(last), size=S["name_pt"], bold=True)

    # Contact line, centered, with working links
    p = _para(doc, align=WD_ALIGN_PARAGRAPH.CENTER, after=2)
    for i, item in enumerate(spec["contact"]):
        if i:
            _font(p.add_run(" | "), size=S["contact_pt"])
        if isinstance(item, dict):
            _hyperlink(p, item["url"], item["text"])
        else:
            _font(p.add_run(item), size=S["contact_pt"])

    for section in spec["sections"]:
        kind = section["kind"]
        if not (section.get("entries") or section.get("lines") or section.get("text")):
            continue  # never write an empty section or an orphaned heading
        _heading(doc, section["title"])
        if kind == "about":
            _rich(_para(doc), section["text"])
        elif kind == "education":
            for e in section["entries"]:
                _row(doc, e["school"], e.get("place", ""), left_bold=True)
                _row(doc, e["degree"], e.get("date", ""), right_style="date")
                for b in e.get("bullets", []):
                    _bullet(doc, b)
        elif kind in ("experience", "projects"):
            for e in section["entries"]:
                _row(doc, e["org"], e.get("place", ""), left_bold=True)
                for r in e.get("roles", []):
                    _row(doc, r["title"], r.get("dates", ""), right_style="date")
                for b in e.get("bullets", []):
                    _bullet(doc, b)
        elif kind == "skills":
            for line in section["lines"]:
                p = _para(doc)
                _font(p.add_run(line["label"] + ": "), bold=True)
                _font(p.add_run(line["items"]))
        elif kind == "list":
            for line in section["lines"]:
                _bullet(doc, line)
    Path(out_path).parent.mkdir(parents=True, exist_ok=True)
    doc.save(str(out_path))
    return out_path


def plain_text(spec):
    """Flat text of a spec, for lint checks."""
    out = [" ".join(spec["name"]), " | ".join(i if isinstance(i, str) else i["text"] for i in spec["contact"])]
    for s in spec["sections"]:
        out.append(s["title"])
        if s["kind"] == "about":
            out.append(s["text"])
        for e in s.get("entries", []) or []:
            out += [v for v in e.values() if isinstance(v, str)]
            out += [r["title"] + " " + r.get("dates", "") for r in e.get("roles", [])]
            out += e.get("bullets", [])
        for line in s.get("lines", []) or []:
            out.append(line if isinstance(line, str) else line["label"] + ": " + line["items"])
    return "\n".join(out).replace("**", "")


if __name__ == "__main__":
    build(json.loads(Path(sys.argv[1]).read_text()), sys.argv[2])
    print(sys.argv[2])
