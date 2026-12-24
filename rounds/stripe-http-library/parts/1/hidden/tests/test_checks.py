import asyncio
import io

import httpx

# ---- uploads


def capture(sent):
    def handler(request):
        request.read()
        sent.append(request)
        return httpx.Response(201)

    return httpx.MockTransport(handler)


def upload(**kwargs):
    sent = []
    httpx.Client(transport=capture(sent)).post("https://storage.test/notes", **kwargs)
    return sent[0]


def assert_exact_length(request):
    assert "Transfer-Encoding" not in request.headers
    assert int(request.headers["Content-Length"]) == len(request.content)


def test_length_of_text_in_other_scripts():
    for text in ["é", "日本語のメモ", "done 🎉🎉", "naïve\r\ncafé" * 500]:
        request = upload(files={"note": ("note.txt", text)})
        assert_exact_length(request)
        assert text.encode("utf-8") in request.content


def test_length_with_several_files_and_fields():
    request = upload(
        data={"title": "Ünïcode", "tags": ["á", "b"]},
        files=[
            ("note", ("a.txt", "São Paulo")),
            ("note", ("b.txt", "plain")),
            ("note", ("c.txt", "Zürich", "text/plain", {"X-Part": "3"})),
        ],
    )
    assert_exact_length(request)


def test_length_of_other_kinds_of_content():
    for content in ["plain ascii", b"\x00\xff raw", io.BytesIO("ção".encode())]:
        assert_exact_length(upload(files={"f": ("f.bin", content)}))


def test_length_with_async_client():
    sent = []

    async def main():
        async def handler(request):
            await request.aread()
            sent.append(request)
            return httpx.Response(201)

        async with httpx.AsyncClient(transport=httpx.MockTransport(handler)) as client:
            await client.post("https://storage.test/", files={"n": ("n.txt", "olá")})

    asyncio.run(main())
    assert_exact_length(sent[0])


# ---- digest login

CHALLENGE = 'Digest realm="r", nonce="n", qop="auth"'


def digest_server(seen, set_cookies=(), accept=True):
    """Records each request. Asks for a login, then accepts whatever comes back."""

    def handler(request):
        seen.append(request.headers.get("Cookie"))
        if accept and request.headers.get("Authorization", "").startswith("Digest "):
            return httpx.Response(200)
        headers = [("WWW-Authenticate", CHALLENGE)]
        headers += [("Set-Cookie", value) for value in set_cookies]
        return httpx.Response(401, headers=headers)

    return httpx.MockTransport(handler)


def names(cookie_header):
    pairs = [p.strip() for p in (cookie_header or "").split(";") if p.strip()]
    return dict(p.split("=", 1) for p in pairs)


def login(seen, client_kwargs=None, **server):
    client = httpx.Client(transport=digest_server(seen, **server), **(client_kwargs or {}))
    return client.get("https://reports.test/x", auth=httpx.DigestAuth("u", "p"))


def test_every_cookie_from_the_challenge_goes_back():
    seen = []
    login(
        seen,
        set_cookies=[
            "session=abc; Path=/; HttpOnly",
            "route=node-2; Path=/; Secure; Max-Age=600",
        ],
    )
    assert len(seen) == 2
    assert names(seen[1]) == {"session": "abc", "route": "node-2"}


def test_login_without_any_cookie():
    seen = []
    assert login(seen).status_code == 200
    assert [names(header) for header in seen] == [{}, {}]


def test_login_keeps_cookies_already_on_the_client():
    for set_cookies in [(), ("session=abc; Path=/",)]:
        seen = []
        response = login(
            seen, client_kwargs={"cookies": {"theme": "dark"}}, set_cookies=set_cookies
        )
        assert response.status_code == 200
        assert names(seen[-1])["theme"] == "dark"


def test_wrong_login_is_tried_only_once_more():
    seen = []
    response = login(seen, set_cookies=["session=abc; Path=/"], accept=False)
    assert response.status_code == 401
    assert len(seen) == 2


def test_cookie_login_with_async_client():
    seen = []

    async def main():
        transport = digest_server(seen, set_cookies=["session=abc; Path=/"])
        async with httpx.AsyncClient(transport=transport) as client:
            auth = httpx.DigestAuth("u", "p")
            await client.get("https://reports.test/x", auth=auth)

    asyncio.run(main())
    assert names(seen[1]) == {"session": "abc"}


# ---- repeated headers


def sent_headers(client_headers=None, request_headers=None):
    seen = []

    def handler(request):
        seen.extend(
            (k.lower(), v)
            for k, v in request.headers.multi_items()
            if k.lower().startswith("x-")
        )
        return httpx.Response(200)

    client = httpx.Client(
        transport=httpx.MockTransport(handler), headers=client_headers
    )
    client.get("https://api.test/", headers=request_headers)
    return seen


def test_repeated_headers_set_on_the_client():
    pairs = [("X-Tag", "a"), ("X-Tag", "b")]
    assert sent_headers(client_headers=pairs) == [("x-tag", "a"), ("x-tag", "b")]


def test_request_headers_replace_the_client_ones():
    got = sent_headers(
        client_headers=[("X-Tag", "old1"), ("X-Tag", "old2"), ("X-Keep", "k")],
        request_headers={"x-tag": "new"},
    )
    assert sorted(got) == [("x-keep", "k"), ("x-tag", "new")]


def test_repeated_request_headers_replace_the_client_one():
    got = sent_headers(
        client_headers={"X-TAG": "old"},
        request_headers=[("x-tag", "1"), ("X-Tag", "2"), ("x-tag", "3")],
    )
    assert got == [("x-tag", "1"), ("x-tag", "2"), ("x-tag", "3")]


def test_updating_headers_directly():
    headers = httpx.Headers([("a", "0"), ("b", "0"), ("b", "1")])
    headers.update([("B", "2"), ("c", "3"), ("c", "4")])
    assert sorted(headers.multi_items()) == [
        ("a", "0"),
        ("b", "2"),
        ("c", "3"),
        ("c", "4"),
    ]
    headers.update({"c": "5"})
    assert headers.get_list("c") == ["5"]
