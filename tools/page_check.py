"""Real page count: render each .docx to PDF and count pages.

Uses Microsoft Word on a Mac when it's installed (closest to what recruiters
see), otherwise LibreOffice (soffice). PDFs go to resumes/pdf/, results to
resumes/pages.json. Unchanged files are skipped.

Usage:
  python tools/page_check.py --all
  python tools/page_check.py resumes/a.docx resumes/b.docx
  python tools/page_check.py --all --engine libreoffice     # force an engine
"""
import json
import platform
import shutil
import subprocess
import sys
import tempfile
from pathlib import Path

from pypdf import PdfReader

sys.path.insert(0, str(Path(__file__).resolve().parent))
from common import ROOT, PAGES, PROFILE, load_json, save_json  # noqa: E402

OUT = ROOT / "resumes" / "pdf"
WORD_SCRIPT = '''
on run argv
  tell application "Microsoft Word"
    with timeout of 180 seconds
      set display alerts to alerts none
      open (POSIX file (item 1 of argv))
      set d to active document
      save as d file name (item 2 of argv) file format format PDF
      close d saving no
    end timeout
  end tell
end run
'''


def pick_engine():
    if "--engine" in sys.argv:
        return sys.argv[sys.argv.index("--engine") + 1]
    if platform.system() == "Darwin" and Path("/Applications/Microsoft Word.app").exists():
        return "word"
    if shutil.which("soffice") or shutil.which("libreoffice"):
        return "libreoffice"
    if Path("/Applications/LibreOffice.app/Contents/MacOS/soffice").exists():
        return "libreoffice"
    sys.exit("No renderer found. Install LibreOffice (free) or Microsoft Word, then run this again.")


def soffice():
    return shutil.which("soffice") or shutil.which("libreoffice") or "/Applications/LibreOffice.app/Contents/MacOS/soffice"


def render(docx, engine):
    pdf = OUT / (docx.stem + ".pdf")
    if engine == "word":
        # Word is sandboxed; work inside its container to avoid file-access prompts.
        box = Path.home() / "Library/Containers/com.microsoft.Word/Data/tmp/resumes"
        box.mkdir(parents=True, exist_ok=True)
        tin, tout = box / docx.name, box / pdf.name
        shutil.copy(docx, tin)
        with tempfile.NamedTemporaryFile("w", suffix=".applescript", delete=False) as f:
            f.write(WORD_SCRIPT)
        r = subprocess.run(["osascript", f.name, str(tin), str(tout)], capture_output=True, text=True)
        if r.returncode or not tout.exists():
            raise RuntimeError(r.stderr.strip()[-300:] or "Word did not export a PDF")
        shutil.move(tout, pdf)
        tin.unlink(missing_ok=True)
    else:
        with tempfile.TemporaryDirectory() as tmp:
            r = subprocess.run([soffice(), "--headless", "--convert-to", "pdf", "--outdir", tmp, str(docx)],
                               capture_output=True, text=True, timeout=180)
            made = Path(tmp) / pdf.name
            if not made.exists():
                raise RuntimeError(r.stderr.strip()[-300:] or "LibreOffice did not export a PDF")
            shutil.move(made, pdf)
    return len(PdfReader(str(pdf)).pages)


def main():
    OUT.mkdir(parents=True, exist_ok=True)
    engine = pick_engine()
    all_mode = "--all" in sys.argv
    files = sorted((ROOT / "resumes").glob("*.docx")) if all_mode else [Path(a) for a in sys.argv[1:] if a.endswith(".docx")]
    res = load_json(PAGES, {})
    maxp = (load_json(PROFILE, {}) or {}).get("rules", {}).get("max_pages", 1)
    over = []
    for f in files:
        f = f.resolve()
        prev = res.get(f.stem, {})
        if all_mode and prev.get("pages") and prev.get("mtime") == f.stat().st_mtime and (OUT / (f.stem + ".pdf")).exists():
            if prev["pages"] > maxp:
                over.append(f.name)
            continue
        try:
            n = render(f, engine)
            res[f.stem] = {"pages": n, "mtime": f.stat().st_mtime, "engine": engine}
            print(f"{n}\t{f.name}", flush=True)
            if n > maxp:
                over.append(f.name)
        except Exception as e:
            res[f.stem] = {"pages": None, "error": str(e)}
            print(f"ERR\t{f.name}\t{e}", flush=True)
        save_json(PAGES, res)
    print(f"engine={engine}; {len(over)} over {maxp} page(s)" + (": " + ", ".join(over) if over else ""))
    sys.exit(1 if over else 0)


if __name__ == "__main__":
    main()
