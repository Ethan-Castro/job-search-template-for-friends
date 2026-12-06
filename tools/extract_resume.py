"""Pull plain text out of the resumes in inbox/ (PDF, DOCX, TXT or MD).

Writes inbox/<name>.txt next to each file so the agent can read it, and prints
the text. Links found in PDFs and DOCX files are listed at the end, because
they often hold the LinkedIn, GitHub or portfolio URL.

Usage: python tools/extract_resume.py            # every file in inbox/
       python tools/extract_resume.py inbox/my_resume.pdf
"""
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
from common import ROOT  # noqa: E402


def from_pdf(p):
    from pypdf import PdfReader
    r = PdfReader(str(p))
    text = "\n".join(page.extract_text() or "" for page in r.pages)
    links = []
    for page in r.pages:
        for a in page.get("/Annots") or []:
            a = a.get_object()
            uri = (a.get("/A") or {}).get("/URI")
            if uri:
                links.append(str(uri))
    return text, links


def from_docx(p):
    from docx import Document
    d = Document(str(p))
    text = "\n".join(par.text for par in d.paragraphs)
    for t in d.tables:
        for row in t.rows:
            text += "\n" + " | ".join(c.text for c in row.cells)
    links = [r.target_ref for r in d.part.rels.values() if r.reltype.endswith("/hyperlink")]
    return text, links


def main():
    inbox = sorted(p for p in (ROOT / "inbox").iterdir()
                   if p.suffix.lower() in {".pdf", ".docx", ".txt", ".md"} and p.name != "README.md")
    stems = {p.stem for p in inbox if p.suffix.lower() in {".pdf", ".docx"}}
    # skip the .txt files this script wrote earlier
    files = [Path(a) for a in sys.argv[1:]] or [p for p in inbox if not (p.suffix.lower() == ".txt" and p.stem in stems)]
    if not files:
        sys.exit("No resume found in inbox/. Ask the user to drop a PDF or DOCX there, or to paste the text.")
    for f in files:
        if f.suffix.lower() == ".pdf":
            text, links = from_pdf(f)
        elif f.suffix.lower() == ".docx":
            text, links = from_docx(f)
        else:
            text, links = f.read_text(encoding="utf-8", errors="replace"), []
        if links:
            text += "\n\nLINKS FOUND IN FILE:\n" + "\n".join(dict.fromkeys(links))
        if f.suffix.lower() in {".pdf", ".docx"}:
            f.with_suffix(".txt").write_text(text, encoding="utf-8")
        print(f"===== {f.name} =====\n{text}\n")
        if len(text.strip()) < 200:
            print("WARNING: very little text came out. The file may be a scanned image. Ask the user for a text PDF, DOCX, or pasted text.")


if __name__ == "__main__":
    main()
