"""Signing in to thita.ai, for paid rounds only. Nothing here runs until the learner chooses to sign in. Free rounds never call the network."""
import contextlib
import json
import os
import urllib.error
import urllib.request

from .folder import RoundError, home

API = os.environ.get("THITA_API", "https://api.thita.ai") + "/api/editor-rounds"
OWN = "https://thita.ai/"                         # the only addresses the site may send a learner to
WEB = OWN + "interview-rounds"
OFFLINE = "Couldn't reach thita.ai. Check your internet connection and try again. Nothing was lost."


class Refused(Exception):
    """The site answered, and the answer was no."""

    def __init__(self, status, body):
        super().__init__(body.get("message") or f"thita.ai answered {status}")
        self.status, self.code, self.body = status, body.get("code", ""), body


class NoAnswer(RoundError):
    """Sent, but nothing came back, so nobody here knows if it was done."""


class StayHere(urllib.request.HTTPRedirectHandler):
    """A redirect could carry the sign-in to another address."""

    def redirect_request(self, *args):
        return None


def token_file():
    return home() / "account.json"


def token():
    try:
        return json.loads(token_file().read_text(encoding="utf-8"))["token"]
    except (OSError, ValueError, KeyError, TypeError):
        return None


def keep(value):
    home().mkdir(parents=True, exist_ok=True)
    f = token_file()
    f.unlink(missing_ok=True)
    with open(os.open(f, os.O_WRONLY | os.O_CREAT | os.O_EXCL, 0o600), "w", encoding="utf-8") as out:
        json.dump({"token": value}, out)


def forget():
    token_file().unlink(missing_ok=True)


def call(path, body=None, method="POST", signed=True, seconds=60):
    headers = {"Content-Type": "application/json", "User-Agent": "thita-interview-mcp"}
    if signed:
        if not (t := token()):
            raise Refused(401, {"code": "signed_out"})
        headers["Authorization"] = f"Bearer {t}"
    req = urllib.request.Request(API + path, None if method in ("GET", "DELETE") else json.dumps(body or {}).encode(), headers, method=method)
    try:
        with urllib.request.build_opener(StayHere).open(req, timeout=seconds) as r:
            return r.status, json.loads(r.read() or b"{}")
    except urllib.error.HTTPError as e:
        body = {}
        with contextlib.suppress(ValueError, OSError):
            body = json.loads(e.read())
        if isinstance(body, dict) and isinstance(body.get("detail"), dict):
            body = body["detail"]
        if e.code == 401 and signed:
            forget()
        raise Refused(e.code, body if isinstance(body, dict) else {}) from None
    except TimeoutError:
        raise NoAnswer(OFFLINE) from None
    except urllib.error.URLError as e:             # never got through: a refused connection or no internet
        raise (NoAnswer if isinstance(e.reason, TimeoutError) else RoundError)(OFFLINE) from None
    except (OSError, ValueError):                  # got through, then the reply was cut off
        raise NoAnswer(OFFLINE) from None


# ---- the three steps of signing in

def begin():
    """{device_code, user_code, verify_url, expires_in, interval}"""
    got = call("/device/start", signed=False)[1]
    if not str(got.get("verify_url", "")).startswith(OWN):
        raise RoundError("thita.ai sent an address that isn't its own, so sign-in was stopped.")
    return got


def finish(device_code):
    """True once the learner has pressed Connect on the site. False while we wait."""
    try:
        status, got = call("/device/token", {"device_code": device_code}, signed=False)
    except Refused as e:
        if e.status == 410:
            raise RoundError("That code has expired or was already used. Start signing in again.") from None
        raise
    if status == 202 or not got.get("token"):
        return False
    keep(got["token"])
    return True


def me():
    """{plan, unlocked}, or None when nobody is signed in."""
    if not token():
        return None
    try:
        return call("/me", method="GET", seconds=15)[1]
    except Refused as e:
        if e.status == 401:
            return None
        raise


def sign_out():
    with contextlib.suppress(Refused, RoundError):
        call("/tokens/current", method="DELETE", seconds=15)
    forget()
