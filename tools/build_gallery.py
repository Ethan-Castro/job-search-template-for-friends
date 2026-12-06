"""Build site/index.html: one page to browse every role and its resume.

Open it straight from disk (double-click). It links to the PDFs in
resumes/pdf/ and the job postings. Applied checkboxes are saved in your
browser; the source of truth is still jobs/roles.json.

Usage: python tools/build_gallery.py
"""
import html
import json
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
from common import ROOT, load_profile, load_roles  # noqa: E402

PAGE = """<!DOCTYPE html>
<html lang="en"><head><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1">
<title>__TITLE__</title>
<style>
:root{--ink:#1d1d1f;--mute:#6e6e73;--line:#e5e5ea;--bg:#fafafa;--accent:#1f3864}
*{box-sizing:border-box}body{margin:0;font:15px/1.45 -apple-system,BlinkMacSystemFont,"Segoe UI",Roboto,sans-serif;color:var(--ink);background:var(--bg)}
header{padding:28px 32px 12px}h1{margin:0 0 4px;font-size:24px}p.sub{margin:0;color:var(--mute)}
.bar{display:flex;gap:10px;flex-wrap:wrap;padding:12px 32px;position:sticky;top:0;background:var(--bg);border-bottom:1px solid var(--line)}
input,select{font:inherit;padding:7px 10px;border:1px solid var(--line);border-radius:8px;background:#fff}
input[type=search]{flex:1;min-width:220px}
main{padding:16px 32px 48px;display:grid;grid-template-columns:repeat(auto-fill,minmax(320px,1fr));gap:14px}
.card{background:#fff;border:1px solid var(--line);border-radius:12px;padding:16px;display:flex;flex-direction:column;gap:6px}
.card.done{opacity:.55}.co{font-weight:700}.role{font-size:16px}.meta{color:var(--mute);font-size:13px}
.fit{display:inline-block;font-size:12px;padding:2px 8px;border-radius:99px;background:#eef1f7;color:var(--accent);font-weight:600}
.why{font-size:13px}.links{display:flex;gap:12px;margin-top:auto;padding-top:8px;align-items:center;font-size:14px}
a{color:var(--accent)}label{margin-left:auto;font-size:13px;color:var(--mute);display:flex;gap:6px;align-items:center}
</style></head><body>
<header><h1>__TITLE__</h1><p class="sub" id="count"></p></header>
<div class="bar"><input type="search" id="q" placeholder="Search company, role, location">
<select id="fit"><option value="">All fits</option><option>Strong</option><option>Moderate</option><option>Stretch</option></select>
<select id="st"><option value="">All</option><option value="todo">Not applied</option><option value="done">Applied</option></select></div>
<main id="grid"></main>
<script>
const ROLES = __DATA__;
const KEY = "applied:" + document.title;
const applied = JSON.parse(localStorage.getItem(KEY) || "{}");
const esc = s => String(s ?? "").replace(/[&<>"]/g, c => ({"&":"&amp;","<":"&lt;",">":"&gt;",'"':"&quot;"}[c]));
function draw(){
  const q = document.getElementById("q").value.toLowerCase(), f = document.getElementById("fit").value, st = document.getElementById("st").value;
  const rows = ROLES.filter(r => (!f || r.fit === f) && (!q || (r.company + " " + r.role + " " + r.location).toLowerCase().includes(q))
    && (!st || (st === "done") === !!(applied[r.slug] || r.applied)));
  document.getElementById("count").textContent = rows.length + " of " + ROLES.length + " roles";
  document.getElementById("grid").innerHTML = rows.map(r => {
    const done = !!(applied[r.slug] || r.applied);
    return `<div class="card ${done ? "done" : ""}"><div><span class="co">${esc(r.company)}</span> <span class="fit">${esc(r.fit)}</span></div>
    <div class="role">${esc(r.role)}</div><div class="meta">${esc(r.location)}${r.pay ? " · " + esc(r.pay) : ""}</div>
    <div class="why">${esc(r.why)}</div><div class="links">
    ${r.pdf ? `<a href="${esc(r.pdf)}" target="_blank">Resume PDF</a>` : ""}${r.docx ? `<a href="${esc(r.docx)}">.docx</a>` : ""}
    ${r.link ? `<a href="${esc(r.link)}" target="_blank" rel="noopener">Posting</a>` : ""}
    <label><input type="checkbox" data-s="${esc(r.slug)}" ${done ? "checked" : ""}>Applied</label></div></div>`;
  }).join("");
}
document.addEventListener("input", e => {
  if (e.target.dataset.s) { applied[e.target.dataset.s] = e.target.checked; localStorage.setItem(KEY, JSON.stringify(applied)); }
  draw();
});
draw();
</script></body></html>
"""


def main():
    p = load_profile()
    title = f"{p['name']['first'].title()} {p['name']['last'].title()}: job search"
    data = []
    for r in load_roles():
        slug = r.get("slug", "")
        pdf = ROOT / "resumes" / "pdf" / f"{slug}.pdf"
        docx = ROOT / "resumes" / f"{slug}.docx"
        data.append({"slug": slug, "company": r.get("company", ""), "role": r.get("role", ""), "fit": r.get("fit", ""),
                     "location": r.get("location", ""), "pay": r.get("pay_posted", ""), "why": r.get("why_fit", ""),
                     "link": r.get("link", ""), "applied": r.get("status") in {"Applied", "Interview", "Offer", "Rejected"},
                     "pdf": f"../resumes/pdf/{slug}.pdf" if slug and pdf.exists() else "",
                     "docx": f"../resumes/{slug}.docx" if slug and docx.exists() else ""})
    out = PAGE.replace("__TITLE__", html.escape(title)).replace("__DATA__", json.dumps(data).replace("</", "<\\/"))
    (ROOT / "site").mkdir(exist_ok=True)
    (ROOT / "site" / "index.html").write_text(out, encoding="utf-8")
    print(f"site/index.html: {len(data)} roles")


if __name__ == "__main__":
    main()
