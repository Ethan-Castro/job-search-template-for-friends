"""Shared paths and loaders. Every tool imports from here."""
import json
import re
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
PROFILE = ROOT / "profile" / "candidate.json"
LEDGER = ROOT / "ledger" / "ledger.json"
ROLES = ROOT / "jobs" / "roles.json"
PAGES = ROOT / "resumes" / "pages.json"
USABLE = {"supported", "fair paraphrase"}
KINDS = {"headline", "about", "bullet", "skill_label", "skill_term"}


def load_json(path, default=None):
    path = Path(path)
    if not path.exists():
        return default
    return json.loads(path.read_text(encoding="utf-8"))


def save_json(path, data):
    path = Path(path)
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(json.dumps(data, indent=1, ensure_ascii=False) + "\n", encoding="utf-8")


def load_profile():
    p = load_json(PROFILE)
    if not p:
        raise SystemExit("profile/candidate.json is missing. Run the interview in START_HERE.md first.")
    return p


def load_ledger():
    data = load_json(LEDGER, {"items": []})
    return {i["id"]: i for i in data["items"]}


def load_roles():
    return load_json(ROLES, [])


def entry_keys(profile):
    """Ordered keys for every Experience and Projects entry in the profile."""
    return [e["key"] for e in profile.get("experience", [])] + [e["key"] for e in profile.get("projects", [])]


def slugify(text):
    text = text.replace("&", "and")
    text = re.sub(r"[^A-Za-z0-9]+", "_", text).strip("_")
    return re.sub(r"_+", "_", text)


def role_slug(profile, company, role):
    n = profile["name"]
    return slugify(f"{n['first']} {n['last']}").title() + "_" + slugify(company) + "_" + slugify(role)[:70].strip("_")
