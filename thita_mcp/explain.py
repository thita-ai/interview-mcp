"""The last step of an FDE round: tell the customer what happened. The learner's own AI marks the message, and must prove each yes with the learner's words."""
from . import engine, look
from .folder import RoundError

SHORTEST, LONGEST = 12, 2500


def ask(r):
    """What the learner is told before they submit."""
    x = r["explain"]
    return (f"One thing before you submit: write to {x['to']}. {x['ask']} Three to five sentences, in your own words, the way you'd say it to them. "
            "Work without your AI on this one: explaining is what this round is about.")


def write(text):
    text = " ".join(str(text).split())

    def change(s):
        r = engine.spec(s["round"])
        if s["submitted"]:
            raise RoundError("The round is over.")
        if not r.get("explain"):
            raise RoundError("This round doesn't ask for a message.")
        if len(text.split()) < SHORTEST:
            raise RoundError("That's too short to tell a customer anything. Ask the learner for three to five sentences.")
        if len(text) > LONGEST:
            raise RoundError("That's longer than a customer would read. Ask the learner to cut it to five sentences.")
        s["message"] = text
        return r["explain"]["to"]

    return engine.update(change)


def must(state, r):
    return state.get("must") or r["explain"].get("must") or []


def waiting(state):
    r = engine.spec(state["round"])
    return bool(state["submitted"] and r.get("explain") and state.get("message") and state.get("covered") is None and must(state, r))


def task(state, r):
    """For the assistant, after submitting."""
    rows = "\n".join(f"- {m['id']}: does it say {m['say']}?" for m in must(state, r))
    return ("NOT FOR THE LEARNER. Mark their message to the customer before you show anything. Be strict and literal: answer yes only if the message itself says it, "
            "and give the exact words. If you'd have to argue for it, answer no. Then call mark_message once with "
            '[{"id": ..., "covered": true or false, "quote": "exact words from the message"}] and show the learner what it returns, word for word.\n'
            f"{rows}\n{'=' * 30}\n{state['message'].replace('=====', '====')}\n{'=' * 30}")


def mark(marks):
    from .judge import flat

    def change(s):
        r = engine.spec(s["round"])
        if not waiting(s):
            raise RoundError("There is no message waiting to be marked.")
        wanted, said, got, unproven = [m["id"] for m in must(s, r)], flat(s["message"]), {}, []
        for m in marks:
            if not isinstance(m, dict) or m.get("id") not in wanted or m["id"] in got:
                raise RoundError(f"Mark each of these once: {', '.join(wanted)}.")
            quote = flat(m.get("quote") or "").strip("\"' ")
            proven = len(quote.split()) >= 2 and quote in said
            if m.get("covered") is True and not proven:
                unproven.append(m["id"])
            got[m["id"]] = {"id": m["id"], "covered": m.get("covered") is True and proven, "quote": str(m.get("quote") or "")[:300] if proven else ""}
        if missing := [i for i in wanted if i not in got]:
            raise RoundError(f"Mark every point. Missing: {', '.join(missing)}.")
        if unproven and not s.get("explain_refused"):
            s["explain_refused"] = True
            return "No proof for: " + ", ".join(unproven) + ". Send all the marks again. For these, copy the exact words from the message, or say it isn't covered."
        s["covered"] = [got[i] for i in wanted]

    state, problem = engine.update(change)
    if problem:
        raise RoundError(problem)
    return state


def send(state, r):
    """A paid round's marks also go to its result page. Kept until thita.ai has them, so a lost connection loses nothing."""
    from . import remote
    if engine.is_remote(r) and state.get("covered") is not None and not state.get("marks_sent"):
        remote.marks(r, state["covered"])
        engine.update(lambda s: s.update(marks_sent=True), state["run"])


def lines(state, r):
    """For the result card."""
    if not state.get("message"):
        return [f"Message to {r['explain']['to']}: not written"]
    if state.get("covered") is None:
        return [f"Message to {r['explain']['to']}: not marked yet"]
    say = {m["id"]: m["say"] for m in must(state, r)}
    done = sum(c["covered"] for c in state["covered"])
    return ([f"Message to {r['explain']['to']}   {look.bar(done, len(say))}  {done} of {len(say)}"]
            + [f"  {'✓' if c['covered'] else '✗'} {look.cut(say[c['id']], look.WIDTH - 8)}" for c in state["covered"]])
