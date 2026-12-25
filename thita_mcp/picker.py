"""Pick a kind of round, then a company, and start it. Editors that can show a form get two short pick-lists. The others get a menu in the chat."""
import time
import uuid
from pathlib import Path

import anyio
from mcp import types as mcp_types

from . import account, catalog, engine, look
from .folder import RoundError
from .levels import LEVELS

WAIT = 150                                        # seconds to wait for the learner to press Connect


def can(ctx, mode):
    """Does this editor show forms, or offer to open a link? A bare "elicitation" from an older editor means forms only."""
    try:
        have = ctx.session.client_params.capabilities.elicitation
    except AttributeError:
        return False
    if have is None:
        return False
    return getattr(have, mode) is not None or (mode == "form" and have.url is None)


async def choose(ctx, message, name, title, options):
    """One pick-list. Returns the chosen value, or None if they closed it."""
    schema = {"type": "object", "required": [name], "properties": {name: {"type": "string", "title": title, "oneOf": [{"const": v, "title": t} for v, t in options]}}}
    got = await ctx.session.elicit_form(message, schema, ctx.request_id)
    value = (got.content or {}).get(name) if got.action == "accept" else None
    return value if value in {v for v, _ in options} else None


OPTION = 46                                       # Claude Code cuts a longer choice off
OPEN = "Press → to open the list, then Enter to choose and Enter to go on."      # a form shows three lines of text at most


def row_line(r):
    return look.cut(("🔒 " if r["access"] == "paid" else "") + f"{r['company']}: {r['title']}", OPTION)


def type_line(name, line, free, locked):
    """What it is, if it fits. A lock only when nothing in it is free."""
    whole = f"{name} · {line[0].lower()}{line[1:]}"
    return ("" if free else "🔒 ") + (whole if look.wide(whole) <= OPTION - 3 else name)


# ---- the menu, for editors without forms

def type_menu():
    rows = [(f"{n}.", name, line, ", ".join([f"{free} free"] * bool(free) + [f"{locked} 🔒"] * bool(locked))) for n, (_, name, line, free, locked) in enumerate(catalog.types(), 1)]
    lines = look.table([(a, b, c) for a, b, c, _ in rows])
    counts = [x[3] for x in rows]
    body = [x for line, count in zip(lines, counts) for x in (line, f"    {count}", "")][:-1]
    return ("SHOW THE LEARNER this, word for word, then call practice again with the round_type they pick:\n\n"
            + look.card("What do you want to practice?", body, "thita") + "\n\nSay the name or the number.")


def company_menu(t):
    name, line = catalog.TYPES[t]
    body = []
    for r in catalog.of_type(t):
        lock = "🔒 " if r["access"] == "paid" else ""
        body += [f"{lock}{r['company']}: {r['title']}", *(f"   {x}" for x in look.wrap(r["teaser"], look.WIDTH - 8)),
                 f"   {r['minutes']} minutes · AI help: {catalog.help_name(r)} · {'paid plan' if r['access'] == 'paid' else 'free'}", ""]
    locked = any(r["access"] == "paid" for r in catalog.of_type(t))
    return ("SHOW THE LEARNER this, word for word, then call practice again with this round_type and the company they pick:\n\n"
            + look.card(name, body[:-1], line) + "\n\nSay the company." + (" 🔒 rounds open with any paid Thita plan." if locked else ""))


# ---- signing in and paying

def locked_card(r):
    return look.card(f"🔒 {r['title']}", [f"{r['company']} · {catalog.TYPES[r['type']][0]} · {r['minutes']} minutes", "", *look.wrap(r["teaser"]), "",
                                         "Opens with any paid Thita plan: Pro, Elite or Lifetime."])


def unlock_url(r):
    return f"{account.WEB}/unlock?round={r['id']}"


def status():
    """After connecting or paying: where do they stand?"""
    pending = _pending.get("device")
    if pending and not account.token():
        if not account.finish(pending):
            return "Not connected yet. The learner opens the link, checks the code matches, and presses Connect. Then call unlock again."
        _pending.pop("device", None)
    who = account.me()
    if not who:
        return "Nobody is signed in to Thita here. Free rounds don't need it. To open a locked round, call practice and pick it."
    if who.get("unlocked"):
        return "Connected. Every locked round is open now. Call practice to start one."
    return f"Connected, but there's no paid plan on this account yet. The learner can get one here: {account.WEB}/unlock . Then call unlock again."


def paid_running():
    """The paid round that is running, if there is one."""
    try:
        state = engine.load(set_aside=False)
        r = engine.spec(state["round"])
    except RoundError:
        return None
    return r if not state["submitted"] and engine.is_remote(r) else None


def sign_out():
    if r := paid_running():
        raise RoundError(f"{r['title']} is still running and is scored on thita.ai, so signing out now would stop you handing it in. Submit it or quit the round first.")
    account.sign_out()
    return "Signed out of Thita on this computer. Free rounds still work."


async def reconnect(ctx):
    """Where they stand. Signed out in the middle of a paid round, it signs them in again, so they can hand it in."""
    r = await in_thread(paid_running)
    if r and not account.token() and not _pending.get("device"):
        if problem := await connect(ctx, r):
            return problem
    text = await in_thread(status)
    return text.replace("Call practice to start one.", "Carry on with your round: nothing was lost.") if r and account.token() else text


_pending = {}


async def in_thread(fn, *args):
    return await anyio.to_thread.run_sync(lambda: fn(*args))


async def open_link(ctx, message, url):
    """Offer to open a page. Returns True or False for what they chose, None if this editor can't."""
    if not can(ctx, "url"):
        return None
    got = await ctx.session.elicit_url(message, url, uuid.uuid4().hex, ctx.request_id)
    return got.action == "accept"


async def connect(ctx, r):
    """Signs in through the browser. Returns None once signed in, or what to tell the learner."""
    d = await in_thread(account.begin)
    _pending["device"] = d["device_code"]
    code = d["user_code"]
    opened = await open_link(ctx, f"Connect Thita to open this round. Check that the page shows this code: {code}", d["verify_url"])
    if opened is None:
        return (f"SHOW THE LEARNER this, word for word:\n\n{locked_card(r)}\n\n1. Open {d['verify_url']}\n2. Check that it shows **{code}** and press Connect\n3. Come back and say \"connected\"\n\n"
                "NOT FOR THE LEARNER: when they say so, call unlock.")
    if not opened:
        return f"{locked_card(r)}\n\nNothing was started. Free rounds are open without an account: call practice to see them."
    stop = time.monotonic() + min(WAIT, d.get("expires_in", WAIT))
    while time.monotonic() < stop:
        await anyio.sleep(max(2, d.get("interval", 3)))
        if await in_thread(account.finish, d["device_code"]):
            _pending.pop("device", None)
            return None
    return f"Still waiting for the learner to press Connect on the page with the code {code}. When they say it's done, call unlock."


async def unlock(ctx, r):
    """None if this round may start now, or the reply that says what to do."""
    who = await in_thread(account.me)
    if not who:
        if problem := await connect(ctx, r):
            return problem
        who = await in_thread(account.me)
    if who and who.get("unlocked"):
        return None
    if await open_link(ctx, f"{r['title']} needs a paid Thita plan. Open the page to see plans?", unlock_url(r)) is False:
        return f"{locked_card(r)}\n\nNothing was started. Free rounds stay open: call practice to see them."
    return (f"SHOW THE LEARNER this, word for word:\n\n{locked_card(r)}\n\nSee plans: {unlock_url(r)}\nWhen you have one, come back and say \"unlocked\".\n\n"
            "NOT FOR THE LEARNER: when they say so, call unlock, then practice.")


# ---- the whole thing

def new_folder(round_id):
    """~/thita/<round>, or the next free name beside it."""
    base = Path.home() / "thita"
    for n in range(1, 100):
        p = base / (round_id if n == 1 else f"{round_id}-{n}")
        if not p.exists():
            return str(p)
    raise RoundError(f"There are a lot of old rounds in {base}. Move some away, then try again.")


def busy():
    """A round that is already running comes first."""
    try:
        state = engine.load(set_aside=False)
    except RoundError:
        return None
    if state["submitted"]:
        return None
    r = engine.spec(state["round"])
    left = r["minutes"] - engine.minutes_used(state)
    return ("SHOW THE LEARNER this, word for word:\n\n" + look.card("You have a round running", [
        f"{r['company']}: {r['title']}", f"{look.bar(min(engine.minutes_used(state), r['minutes']), r['minutes'])}  " + (f"{int(left)} minutes left" if left > 0 else f"over time by {int(-left)} minutes"),
        f"In {state['folder']}", "", "Say \"show me the brief\" to carry on, \"submit\" to finish,", "or \"quit the round\" to drop it."])
            + f"\n\n[For the assistant: {LEVELS[state['level']]['reminder']}]")


def match_company(rows, words):
    key = "".join(c for c in words.lower() if c.isalnum())
    return [r for r in rows if key and (key in "".join(c for c in (r["company"] + r["title"]).lower() if c.isalnum()) or key == r["id"].replace("-", ""))]


async def pick(ctx, round_type, company, begin):
    if running := await in_thread(busy):
        return running
    forms, kinds = can(ctx, "form"), catalog.types()
    t = kinds[int(round_type) - 1][0] if round_type.isdigit() and 0 < int(round_type) <= len(kinds) else catalog.find_type(round_type) if round_type else None
    rows = catalog.of_type(t) if t else catalog.everything()
    hits = match_company(rows, company) if company else []
    if company and not hits:
        have = ", ".join(sorted({r["company"] for r in rows}))
        raise RoundError(f"There's no {'round of that kind' if t else 'round'} for {company[:40]} yet. We have: {have}.")
    if len(hits) != 1:
        if not t and not hits:
            if not forms:
                return type_menu()
            t = await choose(ctx, f"What do you want to practice?\n{OPEN}", "round_type", "Round type", [(i, type_line(*rest)) for i, *rest in kinds])
            if not t:
                return "The learner closed the list, so nothing was started."
            rows = catalog.of_type(t)
        rows = hits or rows
        if not forms:
            return company_menu(t) if t and not hits else "Ask the learner which one, then call practice again with its full title as the company:\n" + "\n".join(row_line(r) for r in rows)
        locks = "🔒 needs a paid plan. " if any(r["access"] == "paid" for r in rows) else ""
        head = f"{catalog.TYPES[t][0]}: which company?" if t else "Which round?"
        picked = await choose(ctx, f"{head} {locks}The clock starts once it's set up.\n{OPEN}", "round", "Company", [(r["id"], row_line(r)) for r in rows])
        if not picked:
            return "The learner closed the list, so nothing was started."
        hits = [r for r in rows if r["id"] == picked]
    r = hits[0]
    if r["access"] == "paid" and (reply := await unlock(ctx, r)):
        return reply
    return await in_thread(begin, r["id"], new_folder(r["id"]))
