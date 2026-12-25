"""Writes thita_mcp/paid_rounds.json, the public list of paid rounds, from the private folder that holds them. Names and one-liners only.

    python scripts/paid_rounds.py <folder> [--open | --closed] [--check]

--open shows them, locked, in the picker. Do that only once the site can open them."""
import json
import sys
from pathlib import Path

ROOT = Path(__file__).parent.parent
sys.path.insert(0, str(ROOT))
from thita_mcp.catalog import PAID, SHOWN  # noqa: E402

flags, [folder] = {a for a in sys.argv[1:] if a.startswith("--")}, [a for a in sys.argv[1:] if not a.startswith("--")]
rows = [json.loads(f.read_text(encoding="utf-8")) for f in sorted(Path(folder).glob("*/round.json"))]
if not rows or any(r.get("access") != "paid" for r in rows):
    sys.exit("That folder should hold paid rounds only.")
now = json.loads(PAID.read_text(encoding="utf-8"))
new = {"open": "--open" in flags or (now["open"] and "--closed" not in flags), "rounds": [{k: r[k] for k in SHOWN} for r in rows]}
if "--check" in flags:
    sys.exit(None if new == now else "paid_rounds.json is stale. Run this without --check.")
PAID.write_text(json.dumps(new, indent=1, ensure_ascii=False) + "\n", encoding="utf-8")
print(f"{len(rows)} paid rounds, {'shown' if new['open'] else 'hidden'}")
