# HTTPX

A fully featured HTTP client library for Python, with sync and async APIs.

This is a working copy of [HTTPX](https://github.com/encode/httpx) 0.28.1
(commit `26d48e0634e6ee9cdc0533996db289ce4b430177`), copyright Encode OSS Ltd,
used under the BSD 3-Clause licence in [LICENSE.md](LICENSE.md). It has been
modified for interview practice and trimmed: documentation, some tests and the
optional extras were left out. It is not an official release.

## Quick look

```python
import httpx

with httpx.Client(base_url="https://example.org", headers={"User-Agent": "demo"}) as client:
    r = client.get("/things", params={"page": 2})
    r.raise_for_status()
    client.post("/upload", files={"note": ("note.txt", "hello")})
```

Nothing has to reach the network while you work. `httpx.MockTransport(handler)`
takes a function that receives the `httpx.Request` and returns an
`httpx.Response`:

```python
def handler(request):
    return httpx.Response(200, json={"path": request.url.path})

client = httpx.Client(transport=httpx.MockTransport(handler))
```

## Layout

| Path | What is there |
|---|---|
| `httpx/_client.py` | `Client` and `AsyncClient`: building and sending requests, redirects, auth |
| `httpx/_models.py` | `Request`, `Response`, `Headers`, `Cookies` |
| `httpx/_content.py`, `httpx/_multipart.py` | Request bodies |
| `httpx/_auth.py` | Basic, Digest and netrc authentication |
| `httpx/_urls.py`, `httpx/_urlparse.py` | URLs |
| `httpx/_transports/` | How a request leaves the process |
| `tests/` | The test suite |

## Tests

    .venv/bin/python -m pytest
    .venv/bin/python -m pytest tests/client -k headers
