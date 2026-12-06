"""Build Job_Tracker.xlsx from jobs/roles.json.

Sheets: Roles (one row per role, links, fit, resume file, status), Dropped
(roles screened out and why, from jobs/dropped.json) and Search log (from
jobs/search_log.json). Status and applied dates live in jobs/roles.json, so
update them there (or ask the agent to) and rebuild.

Usage: python tools/build_tracker.py
"""
import sys
from pathlib import Path

from openpyxl import Workbook
from openpyxl.styles import Font, Alignment, PatternFill
from openpyxl.utils import get_column_letter

sys.path.insert(0, str(Path(__file__).resolve().parent))
from common import ROOT, PAGES, load_json, load_roles  # noqa: E402

FIT = {"Strong": 0, "Moderate": 1, "Stretch": 2}
COLS = [("#", 5), ("Company", 20), ("Role", 40), ("Location", 28), ("Pay (posted)", 24), ("Years asked", 12),
        ("Fit", 10), ("Why it fits", 48), ("Gaps", 44), ("Link", 36), ("Resume", 44), ("Pages", 7),
        ("Status", 12), ("Applied", 11), ("Notes", 40)]


def header(ws, cols):
    ws.append([c for c, _ in cols])
    for j, (_, w) in enumerate(cols, 1):
        ws.column_dimensions[get_column_letter(j)].width = w
    for c in ws[1]:
        c.font = Font(bold=True, color="FFFFFF")
        c.fill = PatternFill("solid", fgColor="1F3864")


def main():
    roles = sorted(load_roles(), key=lambda r: (FIT.get(r.get("fit"), 3), r.get("company", "").lower(), r.get("id", 0)))
    pages = load_json(PAGES, {})
    wb = Workbook()
    ws = wb.active
    ws.title = "Roles"
    header(ws, COLS)
    for r in roles:
        slug = r.get("slug", "")
        has = slug and (ROOT / "resumes" / f"{slug}.docx").exists()
        loc = r.get("location", "") + (f" ({r['workplace']})" if r.get("workplace") else "")
        notes = r.get("notes", "")
        if r.get("injection_notes"):
            notes = ("Posting had AI-directed text (ignored): " + r["injection_notes"] + " | " + notes).strip(" |")
        ws.append([r.get("id"), r.get("company"), r.get("role"), loc, r.get("pay_posted", "Not posted"), r.get("years_asked", ""),
                   r.get("fit"), r.get("why_fit", ""), r.get("gaps", ""), r.get("link", ""),
                   f"resumes/{slug}.docx" if has else "", (pages.get(slug) or {}).get("pages"),
                   r.get("status", "To apply"), r.get("applied_date", ""), notes])
        if r.get("link"):
            c = ws.cell(row=ws.max_row, column=10)
            c.hyperlink = r["link"]
            c.font = Font(color="0563C1", underline="single")
    for row in ws.iter_rows(min_row=2):
        for c in row:
            c.alignment = Alignment(wrap_text=True, vertical="top")
    ws.freeze_panes = "C2"
    ws.auto_filter.ref = ws.dimensions

    ws2 = wb.create_sheet("Dropped")
    header(ws2, [("Company", 20), ("Role", 40), ("Link", 40), ("Reason", 60)])
    for d in load_json(ROOT / "jobs" / "dropped.json", []):
        ws2.append([d.get("company"), d.get("role"), d.get("link"), d.get("reason")])
    ws3 = wb.create_sheet("Search log")
    header(ws3, [("Date", 12), ("Where / query", 50), ("Found", 8), ("Kept", 8), ("Notes", 60)])
    for s in load_json(ROOT / "jobs" / "search_log.json", []):
        ws3.append([s.get("date"), s.get("where"), s.get("found"), s.get("kept"), s.get("notes")])
    wb.save(ROOT / "Job_Tracker.xlsx")
    print(f"Job_Tracker.xlsx: {len(roles)} roles")


if __name__ == "__main__":
    main()
