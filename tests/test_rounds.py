"""Checks every round (or the ones named) against the round format. Usage: test_rounds.py [round ids]"""
import os
import sys
import tempfile
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path

ROOT = Path(__file__).parent.parent
sys.path.insert(0, str(ROOT))
os.environ.setdefault("THITA_HOME", tempfile.mkdtemp(prefix="thita-rounds-"))
from thita_mcp import engine, format  # noqa: E402

rounds = [r["id"] for r in engine.all_rounds() if not sys.argv[1:] or r["id"] in sys.argv[1:]]
with ThreadPoolExecutor(4) as ex:
    results = list(ex.map(lambda i: format.check(engine.root_of(i)), rounds))
for name, errs in zip(rounds, results):
    print(("ok    " if not errs else "FAIL  ") + name + "".join(f"\n      - {e}" for e in errs))
sys.exit(any(results) or not rounds)
