"""Small HTTP helpers on the standard library."""

from __future__ import annotations

import json
import time
import urllib.error
import urllib.request

from crg.errors import NetworkError

USER_AGENT = "crg-website-tools/0.1 (https://github.com/clowersresearch/crg-website; mailto:brian.clowers@wsu.edu)"
TIMEOUT_S = 30
# Servers answer 429 (too many requests) or 503 when asked too fast. Wait and
# try again, at most RETRIES more times, then refuse with the last status.
RETRY_STATUS = (429, 503)
RETRIES = 4
MAX_WAIT_S = 60.0


def get_bytes(url: str, headers: dict | None = None) -> bytes:
    """Fetch a URL. Refuses with the URL and status on any failure."""
    req = urllib.request.Request(url, headers={"User-Agent": USER_AGENT, **(headers or {})})
    for attempt in range(RETRIES + 1):
        try:
            return _open(req)
        except urllib.error.HTTPError as exc:
            if exc.code not in RETRY_STATUS or attempt == RETRIES:
                raise NetworkError(f"{url}: server answered HTTP {exc.code}"
                                   + (f" after {attempt + 1} tries" if attempt else "")) from exc
            time.sleep(_wait_s(exc, attempt))
        except urllib.error.URLError as exc:
            raise NetworkError(f"{url}: could not connect ({exc.reason})") from exc
        except TimeoutError as exc:
            raise NetworkError(f"{url}: no answer within {TIMEOUT_S} s") from exc
    raise AssertionError("unreachable: the loop returns or raises")


def _open(req: urllib.request.Request) -> bytes:
    with urllib.request.urlopen(req, timeout=TIMEOUT_S) as resp:
        return resp.read()


def _wait_s(exc: urllib.error.HTTPError, attempt: int) -> float:
    """Seconds to wait before retrying: the server's Retry-After if given, else 2, 4, 8, 16 s."""
    header = exc.headers.get("Retry-After") if exc.headers else None
    try:
        wait = float(header) if header else 2.0 ** (attempt + 1)
    except ValueError:
        wait = 2.0 ** (attempt + 1)
    return min(max(wait, 0.0), MAX_WAIT_S)


def get_json(url: str, headers: dict | None = None) -> dict:
    """Fetch a URL and parse JSON. Refuses on failure or invalid JSON."""
    raw = get_bytes(url, {"Accept": "application/json", **(headers or {})})
    try:
        return json.loads(raw)
    except json.JSONDecodeError as exc:
        raise NetworkError(f"{url}: answer is not valid JSON ({exc})") from exc
