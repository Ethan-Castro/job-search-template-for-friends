"""Recompose every resume from its plan (or only the plans given).

Run after changing the profile, the ledger, compose.py or resume_lib.py.
Prints every plan with errors, lint problems or an over-page estimate.

Usage:
  python tools/rebuild_all.py
  python tools/rebuild_all.py plans/a.plan.json plans/b.plan.json
"""
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
from common import ROOT  # noqa: E402
from compose import run  # noqa: E402

plans = [Path(p) for p in sys.argv[1:]] or sorted((ROOT / "plans").glob("*.plan.json"))
ok, bad = 0, []
for p in plans:
    try:
        out = run(p)
    except Exception as e:  # keep going; report at the end
        bad.append((p.name, f"crashed: {e}"))
        continue
    if out["errors"] or out["lint"] or not out["est_fits"]:
        bad.append((p.name, out["errors"], out["lint"], f"est {out['est_height_pt']}/{out['est_limit_pt']}pt"))
    else:
        ok += 1
print(f"{ok} built cleanly, {len(bad)} need attention")
for b in bad:
    print("  ", b)
sys.exit(1 if bad else 0)
