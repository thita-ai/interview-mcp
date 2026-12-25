"""Picking a round, signing in, paid rounds and the message to the customer, through a real client and a pretend thita.ai."""
import asyncio
import json
import os
import stat
import sys
import tempfile
import threading
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path

ROOT = Path(__file__).parent.parent
tmp = Path(tempfile.mkdtemp())
sys.path.insert(0, str(ROOT))

MUST = [{"id": "what", "say": "what went wrong"}, {"id": "who", "say": "how many customers"}]


def write(root, files):
    for name, text in files.items():
        p = root / name
        p.parent.mkdir(parents=True, exist_ok=True)
        p.write_text(text if isinstance(text, str) else json.dumps(text))


def spec(i, t, **more):
    return {"id": i, "type": t, "access": "free", "company": "Acme", "title": i.title(), "label": "Practice", "kind": "build", "minutes": 30, "level": "chat", "parts": 1, "runner": "pytest",
            "real_round": "", "sources": [], "failing_at_start": 1, "skills": ["x"], "teaser": "A tiny round used only by our tests.",
            "areas": [{"name": "Add", "part": 1, "tests": ["test_add", "test_more"], "where": "m.py", "cause": "c", "fix": "f"}], **more}


REPO = {"repo/m.py": "def add(a, b):\n    raise NotImplementedError\n", "parts/1/brief.md": "Write add.\n", "parts/1/visible/tests/test_one.py": "from m import add\n\ndef test_add():\n    assert add(1, 2) == 3\n"}
HIDDEN = {"parts/1/hidden/tests/test_two.py": "from m import add\n\ndef test_more():\n    assert add(-1, 0) == -1\n"}
write(tmp / "rounds/plain", {**REPO, **HIDDEN, "round.json": spec("plain", "ai-coding", company="Beta")})
write(tmp / "rounds/letters", {**REPO, **HIDDEN, "round.json": spec("letters", "fde-debugging", explain={"to": "Ana, operations", "ask": "Say what happened.", "must": MUST})})
PAID = spec("vault", "fde-coding", access="paid", company="Gamma")
COFFER = spec("coffer", "fde-evals", access="paid", company="Delta", parts=2, explain={"to": "Bo, support", "ask": "Say what you found.", "must": MUST})
COFFER["areas"] = [{"name": "Add", "part": 1}, {"name": "Twice", "part": 2}]


class Site(BaseHTTPRequestHandler):
    connected, plan, calls, submitted = False, False, [], None
    part, marks, fail, revoked, sent = 1, None, {}, False, []

    def log_message(self, *a):
        pass

    def reply(self, status, body):
        data = json.dumps(body).encode()
        self.send_response(status)
        self.send_header("Content-Length", str(len(data)))
        self.end_headers()
        self.wfile.write(data)

    def do_GET(self):
        self.answer({})

    def do_POST(self):
        self.answer(json.loads(self.rfile.read(int(self.headers["Content-Length"] or 0)) or b"{}"))

    def answer(self, body):
        path = self.path.removeprefix("/api/editor-rounds")
        Site.calls.append(path)
        signed = self.headers.get("Authorization") == "Bearer secret-token" and not Site.revoked
        if status := Site.fail.pop(path, None):
            return self.reply(status, {})
        if path == "/device/start":
            return self.reply(200, {"device_code": "dev", "user_code": "ABCD-EFGH", "verify_url": "https://thita.ai/interview-rounds/connect?code=ABCD-EFGH", "expires_in": 900, "interval": 0})
        if path == "/device/token":
            Site.revoked = Site.revoked and not Site.connected
            return self.reply(200, {"token": "secret-token"}) if Site.connected else self.reply(202, {"status": "pending"})
        if not signed:
            return self.reply(401, {"code": "signed_out"})
        if path == "/me":
            return self.reply(200, {"plan": "pro" if Site.plan else "starter", "unlocked": Site.plan})
        if path == "/rounds/vault/open":
            if not Site.plan:
                return self.reply(403, {"code": "locked"})
            shown = {k: v for k, v in PAID.items()} | {"areas": [{"name": "Add", "part": 1}]}
            return self.reply(200, {"run_id": "run1", "spec": shown, "files": [{"path": k, "text": v} for k, v in REPO.items()]})
        if path == "/rounds/coffer/open":
            Site.part = 1
            shown = {**COFFER, "explain": {k: v for k, v in COFFER["explain"].items() if k != "must"}}
            return self.reply(200, {"run_id": "run2", "spec": shown, "files": [{"path": k, "text": v} for k, v in REPO.items()]})
        rows = [{"name": "Add", "part": 1, "passed": 2, "total": 2}, {"name": "Twice", "part": 2, "passed": 0, "total": 1}]
        if path == "/runs/run2/check":
            Site.sent.append([x["path"] for x in body["files"]])
            Site.part = 2
            return self.reply(200, {"ran": True, "areas": rows, "next": {"brief": "Write twice.", "files": []}})
        if path == "/runs/run2/submit":
            if body["part"] != Site.part:
                return self.reply(409, {"code": "wrong_part", "message": "The round is on another part."})
            return self.reply(200, {"ran": True, "areas": rows, "result_url": "https://thita.ai/interview-rounds/result/88", "explain": MUST})
        if path == "/runs/run2/explain":
            Site.marks = body["marks"]
            return self.reply(200, {"marks": body["marks"]})
        if path == "/runs/run1/submit":
            Site.submitted = body
            return self.reply(200, {"ran": True, "areas": [{"name": "Add", "part": 1, "passed": 2, "total": 2}], "result_url": "https://thita.ai/interview-rounds/result/77", "explain": None})
        self.reply(404, {})


site = ThreadingHTTPServer(("127.0.0.1", 0), Site)
threading.Thread(target=site.serve_forever, daemon=True).start()
data = tmp / "paid_rounds.json"
data.write_text(json.dumps({"open": True, "rounds": [{k: PAID[k] for k in ("id", "type", "company", "title", "label", "minutes", "level", "parts", "access", "skills", "teaser")} | x
                                                          for x in ({}, {k: COFFER[k] for k in ("id", "type", "company", "title", "parts")})]}))
os.environ |= {"THITA_ROUNDS": str(tmp / "rounds"), "THITA_HOME": str(tmp / "home"), "THITA_API": f"http://127.0.0.1:{site.server_port}", "HOME": str(tmp / "me")}
from mcp.shared.memory import create_connected_server_and_client_session as connect  # noqa: E402
from mcp.types import ElicitResult  # noqa: E402

from thita_mcp import account, catalog, engine, folder, look, remote, server  # noqa: E402

catalog.PAID = data
asked = []


def client(answers, forms=True):
    """An editor whose learner gives these answers, in order. A form's answer is the text of an option, a link's is True or False."""
    async def answer(ctx, params):
        asked.append(params)
        a = answers.pop(0)
        if params.mode == "url":
            if a:
                Site.connected = True
            return ElicitResult(action="accept" if a else "decline")
        if a is None:
            return ElicitResult(action="cancel")
        [(name, field)] = params.requestedSchema["properties"].items()
        [value] = [o["const"] for o in field["oneOf"] if a in o["title"]]
        return ElicitResult(action="accept", content={name: value})
    return connect(server.mcp._mcp_server, elicitation_callback=answer if forms else None)


async def call(s, name, **a):
    got = await s.call_tool(name, a)
    return got.isError, "\n".join(c.text for c in got.content)


async def main():
    # two lists, then it runs. Free rounds never touch the network
    async with client(["AI coding", "Beta"]) as s:
        bad, text = await call(s, "practice")
        assert not bad and "Write add." in text and "clock has started" in text, text
        assert asked[0].message.startswith("What do you want to practice?") and (tmp / "me/thita/plain/m.py").exists()
        assert not Site.calls, Site.calls
        assert "You have a round running" in (await call(s, "practice"))[1]
        assert "```text" in text and "Beta · AI coding" in text
        (tmp / "me/thita/plain/m.py").write_text("def add(a, b):\n    return a + b\n")
        bad, text = await call(s, "submit_round")
        assert not bad and "1 of 1 done" in text and "2 of 2" in text and "result#" in text and "customer" not in text, text

    # closing the list starts nothing; a named company goes straight there; an unknown one is said plainly
    async with client([None]) as s:
        assert "nothing was started" in (await call(s, "practice"))[1]
        assert "There's no round for Nobody" in (await call(s, "practice", company="Nobody"))[1]

    # no forms: the same two steps as menus
    async with client([], forms=False) as s:
        menu = (await call(s, "practice"))[1]
        assert "1.  FDE: customer bug" in menu and "4.  AI coding" in menu and "1 🔒" in menu and "0 free" not in menu and "Code review" not in menu, menu
        two = (await call(s, "practice", round_type="fde practical coding"))[1]
        assert "🔒 Gamma: Vault" in two and "any paid Thita plan" in two, two

        # locked: connect by hand, then no plan, then a plan
        text = (await call(s, "practice", company="Gamma"))[1]
        assert "ABCD-EFGH" in text and "Vault" in text and not (tmp / "me/thita/vault").exists(), text
        assert "Not connected yet" in (await call(s, "unlock"))[1]
        Site.connected = True
        assert "no paid plan" in (await call(s, "unlock"))[1]
        f = account.token_file()
        assert stat.S_IMODE(f.stat().st_mode) == 0o600
        assert "unlock?round=vault" in (await call(s, "practice", company="Gamma"))[1]
        Site.plan = True
        assert "open now" in (await call(s, "unlock"))[1]
        bad, text = await call(s, "practice", company="Gamma")
        assert not bad and "Write add." in text, text
        work = tmp / "me/thita/vault"
        (work / "m.py").write_text("def add(a, b):\n    return a + b\n")
        assert not list((tmp / "home/paid").rglob("hidden")), "hidden tests must stay on the site"
        for name in (".claude/settings.local.json", ".vscode/x.json", ".env.txt", "sub/.keys/a.txt"):
            (work / name).parent.mkdir(parents=True, exist_ok=True)
            (work / name).write_text("private")
        bad, text = await call(s, "submit_round")
        assert not bad and "result/77" in text and "2 of 2" in text, text
        assert {x["path"] for x in Site.submitted["files"]} >= {"m.py"} and Site.submitted["summary"]["help"] == ["chat"]
        assert not any("private" in x["text"] or "/." in x["path"] for x in Site.submitted["files"]), [x["path"] for x in Site.submitted["files"]]
        assert not any("secret" in x["text"] or x["path"].startswith((".", "/")) for x in Site.submitted["files"])
        assert "result page" in (await call(s, "review_round"))[1]
        await call(s, "unlock", sign_out=True)
        assert not account.token_file().exists()

    # signing in from the editor: the link opens, they press Connect, the round starts by itself
    Site.connected = False
    async with client([True]) as s:
        bad, text = await call(s, "practice", company="Gamma")
        assert not bad and "Write add." in text and "ABCD-EFGH" in asked[-1].message, text
        await call(s, "quit_round")
    account.forget()
    async with client([False]) as s:
        text = (await call(s, "practice", company="Gamma"))[1]
        assert "Nothing was started" in text and not account.token()

    # FDE: no submission without a message, and a yes needs the learner's own words
    async with client([]) as s:
        await call(s, "practice", company="letters")
        work = tmp / "me/thita/letters"
        (work / "m.py").write_text("def add(a, b):\n    return a + b\n")
        bad, text = await call(s, "submit_round")
        assert bad and "Ana, operations" in text and "hasn't been used" in text and "how many customers" not in text, text
        assert (await call(s, "message_customer", message="It broke."))[0]
        await call(s, "message_customer", message="Hi Ana, one alert went out twice because two jobs both sent it. It is fixed now, and nobody else will see it again.")
        text = (await call(s, "submit_round"))[1]
        assert "NOT FOR THE LEARNER" in text and "how many customers" in text
        bad, text = await call(s, "mark_message", marks=[{"id": "what", "covered": True, "quote": "one alert went out twice"}, {"id": "who", "covered": True, "quote": "14 customers"}])
        assert bad and "No proof for: who" in text
        bad, text = await call(s, "mark_message", marks=[{"id": "what", "covered": True, "quote": "one alert went out twice"}, {"id": "who", "covered": True, "quote": "14 customers"}])
        assert not bad and "✓ what went wrong" in text and "✗ how many customers" in text and "1 of 2" in text, text
        code = engine.result_link(engine.load()).split("#")[1]
        import base64
        link = json.loads(base64.urlsafe_b64decode(code + "=" * (-len(code) % 4)))
        assert link["v"] == 2 and link["explain"] == [1, 0] and "Ana" not in json.dumps(link)

    # a paid round survives a lost sign-in, a lost reply and a second chat, and sends only what scoring needs
    Site.connected = Site.plan = True
    async with client([True, True]) as s:
        taken = tmp / "taken"
        taken.mkdir()
        (taken / "mine.py").write_text("x = 1")
        account.keep("secret-token")
        before = Site.calls.count("/rounds/coffer/open")
        assert (await call(s, "start_round", round_id="coffer", folder=str(taken)))[0] and Site.calls.count("/rounds/coffer/open") == before, "a used folder mustn't cost a round"
        text = (await call(s, "practice", company="Delta"))[1]
        assert "are sent there. Nothing else is." in text, text
        work = tmp / "me/thita/coffer"
        write(work, {"m.py": "def add(a, b):\n    return a + b\n", "extra.py": "y = 2\n", "my notes (1).md": "private", "credentials.json": "{}"})
        assert "still running" in (await call(s, "unlock", sign_out=True))[1]

        Site.revoked = True
        bad, text = await call(s, "next_part")
        assert bad and "connect Thita" in text and not account.token(), text
        text = (await call(s, "unlock"))[1]
        assert "Carry on with your round" in text and account.token(), text

        Site.fail["/runs/run2/check"] = 504
        assert "may already be handed in" in (await call(s, "next_part"))[1]
        Site.part = 2                              # the site opened part 2, and its reply never arrived
        await call(s, "message_customer", message="Hi Bo, one reply in four was wrong because the old price list was used. It is fixed from today.")
        bad, text = await call(s, "submit_round")
        assert bad and 'Say "next part"' in text, text
        assert "Write twice." in (await call(s, "next_part"))[1]
        assert set(Site.sent[-1]) == {"m.py", "extra.py", "tests/test_one.py"}, Site.sent[-1]

        assert "NOT FOR THE LEARNER" in (await call(s, "submit_round"))[1]
        Site.fail["/runs/run2/explain"] = 502
        marks = [{"id": "what", "covered": True, "quote": "the old price list was used"}, {"id": "who", "covered": False}]
        bad, text = await call(s, "mark_message", marks=marks)
        assert not bad and "1 of 2" in text and "doesn't have the marks" in text and Site.marks is None, text
        text = (await call(s, "submit_round"))[1]
        assert "result/88" in text and "doesn't have the marks" not in text and Site.marks[0]["covered"] is True, text
        await call(s, "unlock", sign_out=True)

    # what the site sends is not trusted with paths
    for name in ("../x.py", "/etc/x", "a/../../x", ".ssh/x", "a\\b", "", "a b"):
        try:
            remote.safe(name)
        except (folder.RoundError, IndexError):
            continue
        raise AssertionError(name)

    # with the site closed there is no lock anywhere
    data.write_text(json.dumps({"open": False, "rounds": json.loads(data.read_text())["rounds"]}))
    async with client([], forms=False) as s:
        assert "🔒" not in (await call(s, "practice"))[1]

    assert look.bar(9, 10, 5) == "████░" and look.bar(1, 100) == "█" + "░" * 9 and look.bar(0, 0) == "░" * 10 and look.bar(3, 3, 3) == "███"
    print("ALL GOOD")


asyncio.run(main())
