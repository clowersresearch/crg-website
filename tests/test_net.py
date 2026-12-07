import email.message
import urllib.error

import pytest

from crg import net
from crg.errors import NetworkError


def http_error(code, retry_after=None):
    headers = email.message.Message()
    if retry_after is not None:
        headers["Retry-After"] = retry_after
    return urllib.error.HTTPError("https://x", code, "msg", headers, None)


@pytest.fixture
def no_sleep(monkeypatch):
    waits = []
    monkeypatch.setattr(net.time, "sleep", waits.append)
    return waits


def test_retries_429_then_succeeds(monkeypatch, no_sleep):
    answers = [http_error(429, "3"), http_error(429), b"ok"]

    def fake_open(req):
        a = answers.pop(0)
        if isinstance(a, Exception):
            raise a
        return a
    monkeypatch.setattr(net, "_open", fake_open)
    assert net.get_bytes("https://x") == b"ok"
    assert no_sleep == [3.0, 4.0]


def test_gives_up_after_retries(monkeypatch, no_sleep):
    def always_429(req):
        raise http_error(429)
    monkeypatch.setattr(net, "_open", always_429)
    with pytest.raises(NetworkError, match="HTTP 429 after 5 tries"):
        net.get_bytes("https://x")
    assert len(no_sleep) == net.RETRIES


def test_404_is_not_retried(monkeypatch, no_sleep):
    def not_found(req):
        raise http_error(404)
    monkeypatch.setattr(net, "_open", not_found)
    with pytest.raises(NetworkError, match="HTTP 404$"):
        net.get_bytes("https://x")
    assert no_sleep == []
