"""Run the whole finish checklist in order. Use after any change.

  1. ledger.py        validate the ledger, refresh ledger/usable.md
  2. rebuild_all.py   compose every plan into specs/ and resumes/*.docx
  3. page_check.py    real page count for every changed resume, PDFs in resumes/pdf/
  4. qa.py            QA_report.md and questions_for_you.md
  5. build_tracker.py Job_Tracker.xlsx
  6. build_gallery.py site/index.html

Usage: python tools/finish.py
"""
import subprocess
import sys
from pathlib import Path

TOOLS = Path(__file__).resolve().parent
steps = [["ledger.py"], ["rebuild_all.py"], ["page_check.py", "--all"], ["qa.py"], ["build_tracker.py"], ["build_gallery.py"]]
failed = []
for s in steps:
    print(f"\n== {' '.join(s)}", flush=True)
    r = subprocess.run([sys.executable, str(TOOLS / s[0]), *s[1:]])
    if r.returncode:
        failed.append(s[0])
print("\nAll steps passed." if not failed else f"\nNeeds attention: {', '.join(failed)} (see output above).")
sys.exit(1 if failed else 0)
