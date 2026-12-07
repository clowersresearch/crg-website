"""Small HTTP helpers on the standard library."""

from __future__ import annotations

import json
import urllib.error
import urllib.request

from crg.errors import NetworkError

USER_AGENT = "crg-website-tools/0.1 (https://github.com; mailto:brian.clowers@wsu.edu)"
TIMEOUT_S = 30


def get_bytes(url: str, headers: dict | None = None) -> bytes:
    """Fetch a URL. Refuses with the URL and status on any failure."""
    req = urllib.request.Request(url, headers={"User-Agent": USER_AGENT, **(headers or {})})
    try:
        with urllib.request.urlopen(req, timeout=TIMEOUT_S) as resp:
            return resp.read()
    except urllib.error.HTTPError as exc:
        raise NetworkError(f"{url}: server answered HTTP {exc.code}") from exc
    except urllib.error.URLError as exc:
        raise NetworkError(f"{url}: could not connect ({exc.reason})") from exc
    except TimeoutError as exc:
        raise NetworkError(f"{url}: no answer within {TIMEOUT_S} s") from exc


def get_json(url: str, headers: dict | None = None) -> dict:
    """Fetch a URL and parse JSON. Refuses on failure or invalid JSON."""
    raw = get_bytes(url, {"Accept": "application/json", **(headers or {})})
    try:
        return json.loads(raw)
    except json.JSONDecodeError as exc:
        raise NetworkError(f"{url}: answer is not valid JSON ({exc})") from exc
