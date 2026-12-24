"""One test for each thing users have reported."""

import hashlib
from urllib.request import parse_http_list

import httpx


def storage_service(request):
    """Reads as many bytes as the request says it is sending, as a server does."""
    declared = int(request.headers["Content-Length"])
    received = request.read()[:declared]
    boundary = request.headers["Content-Type"].split("boundary=")[1]
    if not received.endswith(f"--{boundary}--\r\n".encode()):
        return httpx.Response(400, text="incomplete upload")
    return httpx.Response(201)


def test_note_with_accents_is_accepted():
    client = httpx.Client(transport=httpx.MockTransport(storage_service))
    note = "Reunião às 10h: rever orçamento, preços e promoções."

    response = client.post(
        "https://storage.test/notes", files={"note": ("note.txt", note)}
    )

    assert response.status_code == 201


def reporting_server(request):
    """Digest login for user "ana", password "s3cret"."""
    challenge = {
        "WWW-Authenticate": 'Digest realm="reports", nonce="n1", qop="auth"',
        "Set-Cookie": "session=f81d4fae; Path=/; HttpOnly",
    }
    scheme, _, rest = request.headers.get("Authorization", "").partition(" ")
    if scheme != "Digest":
        return httpx.Response(401, headers=challenge)

    given = dict(part.split("=", 1) for part in parse_http_list(rest))
    given = {key: value.strip('"') for key, value in given.items()}

    def md5(text):
        return hashlib.md5(text.encode()).hexdigest()

    expected = md5(
        ":".join(
            [
                md5("ana:reports:s3cret"),
                "n1",
                given["nc"],
                given["cnonce"],
                "auth",
                md5(f"{request.method}:{given['uri']}"),
            ]
        )
    )
    logged_in = "session=f81d4fae" in request.headers.get("Cookie", "")
    if given["response"] != expected or not logged_in:
        return httpx.Response(401, headers=challenge)
    return httpx.Response(200, text="report")


def test_digest_login_to_the_reporting_server():
    client = httpx.Client(transport=httpx.MockTransport(reporting_server))

    response = client.get(
        "https://reports.test/monthly", auth=httpx.DigestAuth("ana", "s3cret")
    )

    assert response.status_code == 200


def test_every_value_of_a_repeated_header_is_sent():
    def handler(request):
        return httpx.Response(200, json=request.headers.get_list("X-Tag"))

    client = httpx.Client(transport=httpx.MockTransport(handler))

    response = client.get(
        "https://api.test/", headers=[("X-Tag", "a"), ("X-Tag", "b")]
    )

    assert response.json() == ["a", "b"]
