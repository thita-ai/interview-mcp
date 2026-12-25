"""Thita interview rounds over MCP. The learner's own AI is the assistant; this is the interviewer."""
import functools
import shutil
import uuid
from pathlib import Path

import anyio
from mcp.server.fastmcp import Context, FastMCP

from . import catalog, companies, engine, explain, judge, look, picker, review
from . import folder as files
from .engine import RoundError
from .levels import LEVELS, rules, running

ABOUT = ("Thita runs timed interview practice rounds in the learner's own editor. Use it when someone wants to practice for a company's coding interview or asks "
         "what a company asks, including Forward Deployed Engineer (FDE) interviews. Start with practice: it lets the learner pick a kind of round, then a company, and starts it. Each round has a help level that limits what you, "
         "their AI, may do. The learner asked for this: being too helpful spoils their practice.")


def instructions():
    """Read when a chat starts. While a round is running, its rules come first."""
    try:
        state = engine.load(set_aside=False)      # the first tool call says so if it can't be read
        if not state["submitted"]:
            r = engine.spec(state["round"])
            return running(r["title"], state["folder"], state["level"], bool(r.get("review"))) + "\n\n" + ABOUT
    except Exception:                             # whatever is wrong with a saved round, the server must still start
        pass
    return ABOUT


mcp = FastMCP("thita", instructions=instructions())


ISSUES = "https://github.com/thita-ai/interview-mcp/issues"


def tool(fn):
    """Run each tool in a thread, so a long test run never freezes the chat, and never let a raw error reach the learner."""
    @functools.wraps(fn)
    async def safe(*args, **kwargs):
        try:
            text = await anyio.to_thread.run_sync(functools.partial(fn, *args, **kwargs))
        except RoundError as e:
            raise RoundError(plain(e)) from None
        except OSError as e:
            raise RoundError(plain(blocked(e))) from None
        except Exception as e:                    # a bug of ours. Name its kind only: the message could quote a file of ours
            raise RoundError(f"Thita hit a problem it didn't expect ({type(e).__name__}). Try again. If it keeps happening, please report it: {ISSUES}") from None
        return plain(text)
    return mcp.tool()(safe)


def blocked(e):
    """A file the computer wouldn't let us use, said by name. Copying a folder reports a list of (from, to, reason)."""
    name, why = e.filename, e.strerror
    if isinstance(e, shutil.Error) and e.args and isinstance(e.args[0], list) and e.args[0]:
        name, _, why = e.args[0][0]
        why = str(why).split("] ")[-1].split(": ")[0]
    if name and engine.is_private(str(name)):       # its name and place would point at the hidden tests
        return f"A file Thita needs couldn't be used: {why or 'it is not available'}. Nothing was lost. Try again, or reinstall Thita."
    if not name:
        return f"Something on this computer got in the way: {why or 'a file could not be used'}. Nothing was lost. Try again."
    return f"{Path(str(name)).name} couldn't be used: {why or 'it is not available'}. It's at {name}. Nothing was lost. Fix or move that file, then try again."


def plain(text):
    return str(text).encode("utf-8", "replace").decode("utf-8")


@mcp.tool()
async def practice(ctx: Context, round_type: str = "", company: str = "") -> str:
    """Pick and start a practice round: a kind of round, then a company. Use it whenever the learner wants to practice, or to see what there is and what is locked. Pass round_type or company only if the learner named them."""
    try:
        return plain(await picker.pick(ctx, round_type, company, begin))
    except RoundError as e:
        raise RoundError(plain(e)) from None
    except OSError as e:
        raise RoundError(plain(blocked(e))) from None


@mcp.tool()
async def unlock(ctx: Context, sign_out: bool = False) -> str:
    """Connect Thita, or check whether the learner's plan opens the locked rounds after they connected or paid. Also signs in again if they were signed out during a paid round. Set sign_out only if they ask to sign out of Thita."""
    try:
        return plain(await (picker.in_thread(picker.sign_out) if sign_out else picker.reconnect(ctx)))
    except RoundError as e:
        raise RoundError(plain(e)) from None
    except OSError as e:
        raise RoundError(plain(blocked(e))) from None


THIS_PROCESS = uuid.uuid4().hex      # most editors start a new server for each chat


def say(text, state=None):
    """Every reply during a round ends with the rule in force."""
    if state and not state["submitted"]:
        r = engine.spec(state["round"])
        used = engine.minutes_used(state)
        left = r["minutes"] - used
        clock = f"{look.bar(min(used, r['minutes']), r['minutes'])} " + (f"{int(left)} minutes left" if left > 0 else f"Over time by {int(-left)} minutes")
        text += f"\n\n[{clock}. For the assistant: {LEVELS[state['level']]['reminder']}]"
    return text


def is_review(state):
    return bool(engine.spec(state["round"]).get("review"))


@tool
def list_rounds() -> str:
    """List the practice rounds, and say if one is running."""
    try:
        state = engine.load()
        now = "" if state["submitted"] else f"RUNNING NOW: {state['round']} in {state['folder']}, AI help {LEVELS[state['level']]['name']}\n\n"
    except RoundError as e:
        now = f"{e}\n\n" if "set aside" in str(e) else ""
    return now + "\n".join(f"{r['id']}: {r['title']}. {r['label']}. {r['minutes']} minutes. Usual AI help: {LEVELS[r['level']]['name']}"
                     for r in engine.all_rounds())


@tool
def round_rules() -> str:
    """What you, the assistant, may do in the running round. Call this first in any chat about the round, and again whenever you are unsure."""
    state = engine.load()
    if state["submitted"]:
        return "The round is over, so there are no limits any more."
    return say(rules(state["level"], is_review(state)), state)


@tool
def company_info(company: str) -> str:
    """What a company's practical interview rounds look like, from Thita's research. For questions such as "what does Stripe ask?"."""
    return companies.describe(company)


@tool
def start_round(round_id: str, folder: str, help_level: str = "") -> str:
    """Set up a round in a new or empty folder (absolute path) and start the clock. Leave help_level empty to match the real round."""
    r, state = engine.start(round_id, folder, help_level or None)
    return start_reply(r, state)


def begin(round_id, folder):
    """Used by the picker."""
    return start_reply(*engine.start(round_id, folder))


def start_reply(r, state):
    return brief_reply(r, state, "The setup works, and the clock has started.")


def brief_reply(r, state, clock):
    """Everything the learner needs to work on the round. Shown at the start, and again whenever they ask."""
    parts = f" · {r['parts']} parts" if r["parts"] > 1 else ""
    kind = catalog.TYPES.get(r.get("type"), ("Practice round",))[0]
    lines = [look.card(r["title"], [f"{r['company']} · {kind}", f"{r['minutes']} minutes{parts} · AI help: {LEVELS[state['level']]['name']}"]), "", f"{r['label']}.", ""]
    for n in range(1, state["part"] + 1):
        lines += ([f"Part {n} of {r['parts']}"] if state["part"] > 1 else []) + [engine.brief(r, n), ""]
    lines += [f"Time: {r['minutes']} minutes. {clock}",
              f"Open this folder in your editor: {state['folder']}", "Keep using this chat, or start a new one in that folder. The rules follow you."]
    if cmd := engine.test_command(r):
        lines.append(f"Run the tests from that folder, exactly like this: {cmd}")
        if engine.starts_empty(r) and state["part"] == 1:
            lines.append("They all fail until you've written some code. That's expected.")
    if r["parts"] > 1:
        lines.append(f"There are {r['parts']} parts. When you finish one, say \"next part\". It opens when the hidden tests for this one pass.")
    if r.get("review"):
        lines.append("Say each problem you find with its file, line and why it matters, and your AI will log it with log_finding. At the end, give your verdict"
                     + (" on each pull request" if isinstance(r["review"]["verdict"], list) else "") + ": approve or request changes.")
    if r.get("protected"):
        lines.append(f"Leave {' and '.join(r['protected'])} as they are. Scoring uses the original versions.")
    if engine.is_remote(r):
        lines.append("This round is scored on thita.ai. When you check a part or submit, the round's files, any Python files you added and your message to the customer are sent there. Nothing else is.")
    if r.get("explain"):
        lines.append(f"Before you submit, you'll write a short message to {r['explain']['to']}.")
    lines += [f"AI help: {LEVELS[state['level']]['name']}. {r['real_round']}", "Say \"submit\" when you're done. You can submit once."]
    return say("SHOW THE LEARNER everything between the lines, word for word:\n-----\n" + "\n".join(lines) + "\n-----\n\n"
               f"NOT FOR THE LEARNER. Your own rules for this round:\n{rules(state['level'], bool(r.get('review')))}", state)


@tool
def show_brief() -> str:
    """Show the running round's task again, word for word. Use it in a new chat, when the learner asks what the task is, or if start_round's reply was lost."""
    state = engine.load()
    if state["submitted"]:
        raise RoundError("The round is over.")
    engine.folder_of(state)
    return brief_reply(engine.spec(state["round"]), state, "The clock is running.")


@tool
def run_tests() -> str:
    """Run the tests the learner can see. Says which pass and fail."""
    state = engine.load()
    r = engine.spec(state["round"])
    if not r.get("runner"):
        raise RoundError("This round has no tests to run.")
    got = engine.run_tests(engine.folder_of(state), r, state["part"], hidden=False)
    engine.folder_of(state)                       # said plainly if it moved meanwhile
    if not got and engine.nothing_yet(state["folder"], r, state["part"]):
        return say("There's nothing to test yet. In this round the tests can't run until the learner has written some code, so this is expected.", state)
    if not got:
        return say("The tests couldn't start. Run them in the terminal to see the error.", state)
    return say("\n".join(f"{'pass' if got.get(i) else 'FAIL'}  {i.removeprefix('tests.')}" for i in engine.expected(r, state["part"], hidden=False)), state)


@tool
def next_part() -> str:
    """In a round with parts: test the current part and open the next one if it passes. Only when the learner asks to move on."""
    r, rows, text, state = engine.next_part()
    out = "\n".join(f"  {x['area']}: {x['passed']} of {x['total']}" for x in rows)
    if text is None:
        return say(f"Not there yet. Some tests you can't see are failing:\n{out}", state)
    return say(f"Part {state['part'] - 1} passes.\n\nFOR THE LEARNER, word for word:\nPart {state['part']} of {r['parts']}\n{text}", state)


@tool
def log_finding(file: str, line: int, comment: str, severity: str, pull_request: int = 0) -> str:
    """In a code review round: log one problem the learner reports, in their own words. Severity: blocker, major or minor. Never log your own finds unless the learner agrees with them and tells you to."""
    state, n = engine.log_finding(file, line, comment, severity, pull_request)
    return say(f"Logged. That's {n} so far. Thita hasn't checked it.", state)


@tool
def log_theory(theory: str) -> str:
    """Record, in the learner's own words, what they think is wrong and how they'd check it. Never add your own view."""
    if not theory.strip():
        raise RoundError("There's nothing to record. Pass the learner's idea, in their own words.")
    state = engine.load()
    if engine.spec(state["round"]).get("review"):
        raise RoundError("This is a code review, so nothing was recorded. Use log_finding with the file, the line, what is wrong and why, and how serious it is.")
    first = not state["submitted"] and not engine.changes(engine.folder_of(state), engine.spec(state["round"]), state["part"])["files"]

    def change(s):
        if s["submitted"]:
            raise RoundError("The round is over.")
        if len(s["theories"]) >= 100:
            raise RoundError("That's 100 theories, which is as many as a round keeps.")
        s["theories"].append({"minute": int(engine.minutes_used(s)), "text": theory[:500], "before_first_edit": first})

    return say("Noted. Thita hasn't checked it.", engine.update(change)[0])


@tool
def message_customer(message: str) -> str:
    """In an FDE round, before submitting: record the learner's message to the customer, exactly as they wrote it. Never write, improve or shorten it."""
    state, to = explain.write(message)
    return say(f"Saved for {to}. The learner can send a new one until they submit.", state)


@tool
def mark_message(marks: list[dict]) -> str:
    """After submit_round asks for it: mark the learner's message to the customer, as {"id": point id, "covered": true or false, "quote": exact words from the message}."""
    state = engine.load()
    if state.get("covered") is None or state.get("marks_sent") or not engine.is_remote(engine.spec(state["round"])):
        state = explain.mark(marks)               # already marked but not sent yet: only send it
    return finished(engine.spec(state["round"]), state)


@tool
def time_left() -> str:
    """Show the clock."""
    state = engine.load()
    return say(f"{int(engine.minutes_used(state))} minutes used.", state)


@tool
def set_help_level(help_level: str) -> str:
    """Change how much the AI may help: full, chat, explain or interviewer. Only when the learner asks to change it."""
    if help_level not in LEVELS:
        raise RoundError(f"Help level must be one of: {', '.join(LEVELS)}.")

    def change(s):
        if s["submitted"]:
            raise RoundError("The round is over.")
        s["level"] = help_level
        if help_level not in s["levels_used"]:
            s["levels_used"].append(help_level)
        files.write_rules(s["folder"], s["run"], help_level, is_review(s))      # if this fails, the level isn't saved

    engine.folder_of(engine.load())
    state, _ = engine.update(change)
    return say(f"Help level is now {LEVELS[help_level]['name']}. The result will show it.\n\n{rules(help_level, is_review(state))}", state)


@tool
def round_moved(folder: str) -> str:
    """Tell Thita the learner moved or renamed the round's folder (absolute path)."""
    def change(s):
        s["folder"] = files.moved_to(folder, s["run"], engine.given(engine.spec(s["round"]), 1))
    return say(f"Found it at {folder}.", engine.update(change)[0])


def plural(n, word):
    return f"{n} {word}" + ("" if n == 1 else "s")


def result(r, state):
    """The score, as a card. Everything the learner needs next sits under it."""
    s, used = state["submitted"], int(engine.minutes_used(state))
    areas = [x for x in s["rows"] if x["area"] != "Still working as before"]
    done = sum(x["passed"] == x["total"] for x in areas)
    headline = f"{done} of {len(areas)} {'fixed' if r['kind'] == 'debug' else 'done'}" if areas else "submitted"
    out = [f"{headline} in {plural(used, 'minute')}{' (over time)' if s['late'] else ''}", f"{look.bar(done, len(areas), 20)}" if areas else "", ""]
    if not s["ran"]:
        out += ["Your code didn't start, so no test could run.", ""]
    if s["review"]:
        out += [*review.report(state, r, s["review"]), ""]
    rows = [(x["area"], look.bar(x["passed"], x["total"]) if x["part"] <= state["part"] else "", f"{x['passed']} of {x['total']}" if x["part"] <= state["part"] else "not reached") for x in s["rows"]]
    out += look.table(rows)
    if state.get("message") or r.get("explain"):
        out += ["", *explain.lines(state, r)]
    facts = []
    if r["parts"] > 1:
        facts.append(f"Reached part {state['part']} of {r['parts']}.")
    if s["rows"]:
        facts.append(f"Changed {plural(s['lines'], 'line')} in {plural(len(s['files']), 'file')}.")
        if s["tests_changed"]:
            facts.append("You edited the tests. We scored with the originals.")
    if s["protected_changed"]:
        facts.append(f"You changed {' and '.join(s['protected_changed'])}. We scored with the original, so code that relies on your version may have failed.")
    if state["theories"]:
        facts.append(f"Theories written down: {len(state['theories'])}, {sum(t['before_first_edit'] for t in state['theories'])} before your first edit.")
    facts.append("AI help used: " + ", ".join(LEVELS[l]["name"] for l in state["levels_used"]))
    out += ["", *(w for f in facts for w in look.wrap(f))]
    while "" in out[:1]:
        out.pop(0)
    boxed, link = look.card(r["title"], out, r["company"]), engine.result_link(state)
    after = [f"**See what you missed and how to fix it:** {link}", "Sign in to thita.ai to open it. If the link is cut short it stops working, so copy all of it."]
    try:
        if name := files.save_result(files.folder_of(state), "\n".join([r["title"], *out, link]) + "\n"):
            after.append(f"Saved as {name} in the round's folder.")
    except (OSError, RoundError):
        pass
    after.append("Next, say \"judge my round\" for how you worked with your AI, or \"practice\" to pick another round."
                 + ("" if engine.is_remote(r) else " \"Review the round\" shows the cause of each problem here."))
    return "SHOW THE LEARNER this, word for word. The round is over, so the assistant's rules no longer apply.\n\n" + boxed + "\n\n" + "\n".join(after)


@tool
def submit_round(verdict: str = "", anyway: bool = False, no_message: bool = False) -> str:
    """End the round and run the hidden tests, once. Only when the learner says to submit. In a code review, verdict is "approve" or "request changes". With several pull requests, give one for each in order, separated by commas. Set anyway only if the learner wants to submit code that doesn't start. Set no_message only if they refuse to write to the customer in an FDE round."""
    r, state = engine.submit(verdict, anyway, no_message)
    if engine.unmarked(state):
        return review.task(state, r)
    if explain.waiting(state):
        return explain.task(state, r)
    return finished(r, state)


def finished(r, state):
    """The result, after the marks have reached the result page. If they can't, the result still shows and says so."""
    try:
        explain.send(state, r)
    except RoundError:
        return result(r, state) + "\n\nThe result page doesn't have the marks for your message yet. Say \"submit\" again when you're online, and they'll be sent."
    return result(r, state)


@tool
def mark_findings(marks: list[dict]) -> str:
    """In a code review, after submit_round asks for it: say which known problems each comment describes, as {"finding": number, "describes": [letters], "denies": [letters]}."""
    state = engine.mark(marks)
    return result(engine.spec(state["round"]), state)


@tool
def review_round() -> str:
    """After submitting: what was behind each area, beside the learner's own theories."""
    state = engine.load()
    if not state["submitted"]:
        raise RoundError("Submit first. The causes stay hidden until then.")
    if engine.unmarked(state):
        return review.task(state, engine.spec(state["round"]))
    if engine.is_remote(engine.spec(state["round"])):
        return f"The causes and fixes for this round are on its result page: {engine.result_link(state)}"
    r, s, out = engine.spec(state["round"]), state["submitted"], []
    if s["review"]:
        out += [f"{i['title']} ({i['severity']}, {'found' if x['found'] else 'missed'}), "
                f"{review.lines_of(i)}\n  {i['why']}" for i, x in zip(r["review"]["issues"], s["review"]["issues"])]
    for a, x in zip(engine.areas_of(r), s["rows"]):
        done = "passed" if x["passed"] == x["total"] else "not fully passed" if a["part"] <= state["part"] else "not reached"
        out.append(f"{a['name']} ({done}), {a['where']}\n  {a['cause']}\n  {a['fix']}")
    if state["theories"]:
        out.append("Your theories:\n" + "\n".join(f"  {t['minute']} min: {t['text']}" for t in state["theories"]))
    return "\n\n".join(out)


def submitted():
    state = engine.load()
    if not state["submitted"]:
        raise RoundError("Submit first. Judging starts after the round.")
    return state


def judge_reply(in_new_chat=False):
    state = submitted()
    if state.get("judged"):
        return judge.report(state["judged"])
    if not state.get("conversation"):
        return judge.COPY if not in_new_chat else "The conversation hasn't been saved. Go back to the chat where the round happened and say \"judge my round\" there first."
    if state.get("saved_by") == THIS_PROCESS and not in_new_chat:
        return "If the round's messages are not in this chat, call judge_round again with in_new_chat set to true. Otherwise stop here and tell the learner: your conversation is saved. An AI is too kind to a chat it took part in, so open a new chat in the same folder and say \"judge my round\"."
    engine.update(lambda s: s.update(briefed=True))
    return judge.brief(state, engine.spec(state["round"]))


@tool
def judge_round(in_new_chat: bool = False) -> str:
    """After submitting: judge how the learner worked with their AI. Leave in_new_chat out unless a reply asks for it."""
    return judge_reply(in_new_chat)


@tool
def save_conversation(messages: list[dict]) -> str:
    """Save the round's conversation for judging: a list of {"who": "learner" or "assistant", "text": exact text}. Only when judge_round asks."""
    try:
        talk = judge.clean_conversation(messages)
    except ValueError as e:
        raise RoundError(str(e))
    submitted()

    def change(s):
        if s.get("conversation"):
            raise RoundError("The conversation is already saved.")
        s["conversation"], s["saved_by"] = talk, THIS_PROCESS

    engine.update(change)
    return judge_reply()


@tool
def record_judgement(answers: list[dict]) -> str:
    """Hand in the judge's answers: a list of {"id": check id, "answer": "yes", "no" or "na", "message": number, "quote": exact words}."""
    submitted()

    def change(s):
        if s.get("judged"):
            return None
        if not s.get("conversation"):
            raise RoundError("Save the conversation first, with judge_round.")
        if not s.get("briefed"):
            raise RoundError("Call judge_round first, in a new chat, and answer its checks.")
        try:
            s["judged"] = judge.grade(s, engine.spec(s["round"]), answers)
        except ValueError as e:
            return str(e)

    state, problem = engine.update(change)
    if problem:
        raise RoundError(problem)
    return judge.report(state["judged"]) + ("" if engine.is_remote(engine.spec(state["round"])) else f"\nYour full result now includes this: {engine.result_link(state)}")


@tool
def quit_round() -> str:
    """Give up on the current round without a score. Only when the learner asks. Their files stay where they are."""
    with engine.lock():
        state = engine.load()
        if state["submitted"] and not engine.unmarked(state):
            raise RoundError("The round is already over. Its result is safe, and you can start another one.")
        engine.forget()
    if not files.is_ours(state["folder"], state["run"]):
        return (f"Stopped {engine.spec(state['round'])['title']}. Its folder isn't at {state['folder']} any more, so nothing in it was changed. If the learner moved it, tell them to delete "
                "AGENTS.md and CLAUDE.md there: they still hold the round's rules for their AI.")
    files.remove_rules(state["folder"], state["run"])
    return f"Stopped {engine.spec(state['round'])['title']}. Your files are still in {state['folder']}."


# ---- what the learner can type after a slash

@mcp.prompt(name="practice", title="Practice a round")
def practice_round() -> str:
    """Pick a kind of round, then a company"""
    return "I want to practice. Call Thita's practice tool now, with nothing filled in."


@mcp.prompt(title="Show the task again")
def brief() -> str:
    """Show the running round's task again"""
    return "Show me the task again, with Thita's show_brief."


@mcp.prompt(name="next", title="Next part")
def next_one() -> str:
    """Check this part and open the next"""
    return "I'm done with this part. Call Thita's next_part."


@mcp.prompt(title="Submit")
def submit() -> str:
    """Finish the round and see the score"""
    return "I'm done. Submit my Thita round now."


def main():
    from . import cli
    if not cli.run():
        mcp.run()


if __name__ == "__main__":
    main()
