"""Manage jobs/roles.json, the list of roles you're targeting.

Usage:
  python tools/roles.py add '<json>'            # add one role (skips duplicates by link); prints its id and slug
  python tools/roles.py add-file roles.jsonl    # add many, one JSON object per line
  python tools/roles.py status <id> Applied [YYYY-MM-DD]
  python tools/roles.py list [--todo]           # print id, fit, company, role, status

Role fields: company, role, location, workplace (Remote/Hybrid/On-site), pay_posted,
pay_min_k, pay_max_k, years_asked, fit (Strong/Moderate/Stretch), why_fit, gaps,
link, posting_file, posted_date, verified_open (YYYY-MM-DD), injection_notes, notes.
id, slug and status are filled in for you.
Statuses: To apply, Applied, Interview, Offer, Rejected, Skipped.
"""
import datetime
import json
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
from common import ROLES, load_profile, load_roles, role_slug, save_json  # noqa: E402

STATUSES = {"To apply", "Applied", "Interview", "Offer", "Rejected", "Skipped"}


def add(roles, r, profile):
    if any(x.get("link") and x.get("link") == r.get("link") for x in roles):
        print(f"skip (already listed): {r.get('company')} {r.get('role')}")
        return
    r["id"] = max((x["id"] for x in roles), default=0) + 1
    slug = role_slug(profile, r["company"], r["role"])
    if any(x.get("slug") == slug for x in roles):
        slug += f"_{r['id']}"
    r["slug"] = slug
    r.setdefault("status", "To apply")
    roles.append(r)
    print(f"{r['id']}\t{slug}")


def main():
    if len(sys.argv) < 2:
        sys.exit(__doc__)
    roles, cmd = load_roles(), sys.argv[1]
    if cmd in ("add", "add-file"):
        profile = load_profile()
        items = [json.loads(sys.argv[2])] if cmd == "add" else [
            json.loads(line) for line in Path(sys.argv[2]).read_text().splitlines() if line.strip()]
        for r in items:
            add(roles, r, profile)
        save_json(ROLES, roles)
    elif cmd == "status":
        rid, st = int(sys.argv[2]), sys.argv[3]
        if st not in STATUSES:
            sys.exit(f"status must be one of {sorted(STATUSES)}")
        for r in roles:
            if r["id"] == rid:
                r["status"] = st
                if st == "Applied":
                    r["applied_date"] = sys.argv[4] if len(sys.argv) > 4 else datetime.date.today().isoformat()
                save_json(ROLES, roles)
                print(f"{rid} {r['company']} {r['role']} -> {st}")
                return
        sys.exit(f"no role with id {rid}")
    elif cmd == "list":
        for r in roles:
            if "--todo" in sys.argv and r.get("status", "To apply") != "To apply":
                continue
            print(f"{r['id']}\t{r.get('fit', '')}\t{r['company']}\t{r['role']}\t{r.get('status', '')}")
    else:
        sys.exit(__doc__)


if __name__ == "__main__":
    main()
