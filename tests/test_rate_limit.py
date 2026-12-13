"""Rate limits are waited out, and unreadable files are errors, not absences."""

import httpx
import pytest

from auditor import github


def _client(handler):
    return httpx.Client(transport=httpx.MockTransport(handler))


def test_api_get_waits_for_reset_then_retries():
    calls = []

    def handler(request):
        calls.append(request.url.path)
        if len(calls) == 1:
            return httpx.Response(
                403,
                headers={"x-ratelimit-remaining": "0", "x-ratelimit-reset": "1060"},
            )
        return httpx.Response(200, json={"ok": True})

    slept = []
    with _client(handler) as c:
        r = github.api_get(c, "https://api.github.com/x", sleep=slept.append, clock=lambda: 1000)
    assert r.status_code == 200
    assert len(calls) == 2
    assert slept == [65.0]


def test_api_get_returns_other_errors_unchanged():
    with _client(lambda req: httpx.Response(403, json={"message": "forbidden"})) as c:
        r = github.api_get(c, "https://api.github.com/x", sleep=lambda s: pytest.fail("slept"))
    assert r.status_code == 403


def test_api_get_gives_up_past_the_wait_cap():
    far = str(10_000_000)

    def handler(request):
        return httpx.Response(
            403, headers={"x-ratelimit-remaining": "0", "x-ratelimit-reset": far}
        )

    with _client(handler) as c:
        r = github.api_get(
            c, "https://api.github.com/x", sleep=lambda s: pytest.fail("slept"), clock=lambda: 0
        )
    assert r.status_code == 403


def test_fetch_file_reads_from_raw_host():
    seen = []

    def handler(request):
        seen.append(str(request.url))
        return httpx.Response(200, content=b"hello")

    with _client(handler) as c:
        text = github._fetch_file(c, "o", "r", "main", "docs/a b.md", sleep=lambda s: None)
    assert text == "hello"
    assert seen == ["https://raw.githubusercontent.com/o/r/main/docs/a%20b.md"]


def test_unreadable_listed_file_is_an_error_not_an_absence():
    attempts = []

    def handler(request):
        attempts.append(1)
        return httpx.Response(429)

    with _client(handler) as c, pytest.raises(github.FetchError):
        github._fetch_file(c, "o", "r", "main", "LICENSE", sleep=lambda s: None)
    assert len(attempts) == github.RAW_ATTEMPTS
