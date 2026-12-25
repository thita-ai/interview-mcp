"""What a learner can pick: round types first, then companies. A lock means the round exists and needs a paid plan, never "coming soon"."""
import json
from pathlib import Path

from . import engine
from .levels import LEVELS

TYPES = {                                         # in the order they are offered
    "fde-debugging": ("FDE: customer bug", "Fix it, then explain it to the customer"),
    "fde-coding": ("FDE: practical coding", "The customer's rules keep changing"),
    "fde-evals": ("FDE: write the evaluator", "Prove whether the client's AI is any good"),
    "ai-debugging": ("AI debugging", "Find and fix what's broken"),
    "ai-coding": ("AI coding", "Build with your AI helping"),
    "code-review": ("Code review", "Judge someone else's change"),
}
PAID = Path(__file__).parent / "paid_rounds.json"
SHOWN = ("id", "type", "company", "title", "label", "minutes", "level", "parts", "access", "skills", "teaser")


def paid():
    """Paid rounds this version knows about. Empty until the site can really open them, so no lock leads nowhere."""
    data = json.loads(PAID.read_text(encoding="utf-8"))
    return data["rounds"] if data["open"] else []


def everything():
    free = [{k: r.get(k) for k in SHOWN} | {"access": "free"} for r in engine.all_rounds() if r.get("access", "free") == "free"]
    here = {r["id"] for r in free}
    return free + [r for r in paid() if r["id"] not in here]


def types():
    """[(id, name, line, free, locked)] for the types that have at least one round."""
    rows, out = everything(), []
    for t, (name, line) in TYPES.items():
        mine = [r for r in rows if r["type"] == t]
        if mine:
            out.append((t, name, line, sum(r["access"] == "free" for r in mine), sum(r["access"] == "paid" for r in mine)))
    return out


def of_type(t):
    """Free ones first, then by company."""
    return sorted((r for r in everything() if r["type"] == t), key=lambda r: (r["access"] == "paid", r["company"].lower(), r["title"]))


def find(round_id):
    return next((r for r in everything() if r["id"] == round_id), None)


def find_type(words):
    """The type somebody means by "debugging" or "fde evals". None if it could be several."""
    said = {w for w in "".join(c if c.isalnum() else " " for c in words.lower()).split() if w not in ("a", "an", "the", "round", "rounds", "interview")}
    if words in TYPES:
        return words
    hits = [t for t, (name, _) in TYPES.items() if said and said <= set("".join(c if c.isalnum() else " " for c in f"{t} {name}".lower()).split())]
    return hits[0] if len(hits) == 1 else None


def help_name(r):
    return LEVELS[r["level"]]["name"]
