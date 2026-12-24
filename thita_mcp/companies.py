"""What each company's practical rounds look like, from our research."""
import calendar
import json
from pathlib import Path

from .engine import SITE, RoundError, all_rounds
from .levels import LEVELS

DATA = json.loads((Path(__file__).parent / "companies.json").read_text(encoding="utf-8"))


def month(date):
    """2026-11 as November 2026. A bare year stays as it is."""
    year, _, m = date.partition("-")
    return f"{calendar.month_name[int(m)]} {year}" if m else year


def describe(name):
    key = "".join(c for c in name.lower() if c.isalnum())
    hits = [s for s, c in DATA.items() if key and (key == s.replace("-", "") or key in "".join(x for x in c["company"].lower() if x.isalnum()))]
    if len(hits) != 1:
        raise RoundError("Which company? We have: " + ", ".join(sorted(c["company"] for c in DATA.values())))
    c, here = DATA[hits[0]], {r["title"]: r["id"] for r in all_rounds() if r["company"] == DATA[hits[0]]["company"]}
    out = [f"{c['company']}: practical rounds, from our research"]
    for r in c["rounds"]:
        out.append(f"- {r['title']} ({r['kind']}, about {r['minutes']} minutes, AI: {LEVELS[r['level']]['name']})." + (f" Last seen {month(r['date'])}." if r["date"] else "")
                   + (f" The company's own page: {r['sources'][0]}" if r["sources"] else ""))
    out.append("Practice now: " + ", ".join(f"{t} (start_round {i})" for t, i in here.items()) if here else "No free round for this company here yet.")
    out.append(f"All rounds: {SITE}?company={hits[0]}")
    return "\n".join(out)
