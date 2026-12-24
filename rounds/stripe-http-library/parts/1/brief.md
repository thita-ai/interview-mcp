# Bug squash: an HTTP library

This is HTTPX, a Python HTTP client, checked out on your machine. Three things that users have reported are wrong. There is a failing test for each in `tests/test_reports.py`. Everything else in the test suite passes, and it should stay that way.

Run the tests with:

    .venv/bin/python -m pytest

The reports, in no particular order:

**1. Uploads cut off.** "We attach short text notes to support tickets, passing the text straight in as the file, like `files={"note": ("note.txt", text)}`. The storage service rejects some of them as incomplete. Plain English notes are fine. The ones from our Lisbon office often fail." The storage service needs an exact `Content-Length` for uploads like these. It does not accept chunked requests.

**2. Right password, still 401.** "Our reporting server uses digest authentication. With `httpx.DigestAuth` we get 401 back even though the password is correct. The same login works in a browser." The server's owner says it starts a session when it asks you to log in, and expects a browser to behave like a browser on the next request.

**3. Only one value arrives.** "We send the same header name more than once, as a list of pairs such as `headers=[("X-Tag", "a"), ("X-Tag", "b")]`. The server only sees one of them." Each pair should arrive as its own header line, in the order given. This applies to headers set on a client, headers passed with a single request, and headers added to a `Headers` object with `update()`. A header passed with a request, or given to `update()`, still replaces the existing headers of that name, whatever the letter case.

Work as you would on a library other people depend on: find the cause, keep the change small, and don't change how anything else behaves. You may not finish all three. Say what you are thinking as you go.
