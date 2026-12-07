"""Turn a Crossref work record into a publication page."""

from __future__ import annotations

import html
import re
import time
import urllib.parse

from crg import net
from crg.errors import CrgError
from crg.frontmatter import slugify

DOI_RE = re.compile(r"(10\.\d{4,9}/\S+)", re.IGNORECASE)
_TAG_RE = re.compile(r"<[^>]+>")
_DATE_KEYS = ("published-print", "published-online", "published", "issued")


def normalize_doi(text: str) -> str:
    """Extract a bare lower-case DOI from a DOI, a doi.org link or a line of text.

    Refuses text that contains no DOI.
    """
    m = DOI_RE.search(urllib.parse.unquote(text.strip()))
    if not m:
        raise CrgError(f"'{text.strip()}' does not contain a DOI (expected something like 10.1021/abc.123)")
    return m.group(1).rstrip(".,;)").lower()


def strip_markup(text: str) -> str:
    """Remove JATS/HTML tags and collapse whitespace."""
    return re.sub(r"\s+", " ", html.unescape(_TAG_RE.sub(" ", text or ""))).strip()


# Crossref asks public API users to stay at a few requests per second. A
# first import of a long ORCID record makes ~100 calls in a row.
MIN_INTERVAL_S = 0.5
_last_call = [0.0]


def fetch(doi: str) -> dict:
    """Return the Crossref ``message`` for a DOI, pacing calls MIN_INTERVAL_S apart."""
    wait = _last_call[0] + MIN_INTERVAL_S - time.monotonic()
    if wait > 0:
        time.sleep(wait)
    _last_call[0] = time.monotonic()
    data = net.get_json(f"https://api.crossref.org/works/{urllib.parse.quote(doi)}")
    if "message" not in data:
        raise CrgError(f"Crossref answer for {doi} has no 'message' field")
    return data["message"]


def _date(msg: dict, doi: str) -> tuple[str, int]:
    for key in _DATE_KEYS:
        parts = (msg.get(key) or {}).get("date-parts") or []
        if parts and parts[0] and parts[0][0]:
            p = list(parts[0]) + [1, 1]
            y, m, d = int(p[0]), int(p[1] or 1), int(p[2] or 1)
            return f"{y:04d}-{m:02d}-{d:02d}", y
    raise CrgError(f"Crossref record for {doi} has no publication date in {', '.join(_DATE_KEYS)}")


def to_page(msg: dict, source: str) -> tuple[str, dict, str]:
    """Return (folder slug, header, body) for a Crossref record.

    ``topics`` is left empty on purpose: a reviewer must choose it, and
    ``crg validate`` fails until they do.
    """
    doi = normalize_doi(msg.get("DOI", ""))
    titles = msg.get("title") or []
    if not titles:
        raise CrgError(f"Crossref record for {doi} has no title")
    title = strip_markup(titles[0]).rstrip(".")
    authors = []
    for a in msg.get("author") or []:
        name = " ".join(x for x in (a.get("given"), a.get("family")) if x) or a.get("name")
        if name:
            authors.append(name)
    if not authors:
        raise CrgError(f"Crossref record for {doi} has no authors")
    date, year = _date(msg, doi)
    is_preprint = msg.get("type") == "posted-content"
    venue = (msg.get("container-title") or [None])[0]
    if not venue:
        venue = (msg.get("institution") or [{}])[0].get("name") if is_preprint else None
    if not venue:
        venue = "Preprint" if is_preprint else "[TODO: venue]"
    meta = {
        "title": title,
        "date": date,
        "year": year,
        "authors": authors,
        "venue": strip_markup(venue),
    }
    if msg.get("volume"):
        meta["volume"] = str(msg["volume"])
    pages = msg.get("page") or msg.get("article-number")
    if pages:
        meta["page_range"] = str(pages)
    meta.update({"doi": doi, "topics": [], "source": source, "toc_status": "missing"})
    if is_preprint:
        meta["preprint_only"] = True
    abstract = strip_markup(msg.get("abstract", ""))
    abstract = re.sub(r"^Abstract\s+", "", abstract)
    body = abstract  # empty when Crossref has no abstract; nothing placeholder-like reaches the page
    first_family = ((msg.get("author") or [{}])[0].get("family")) or authors[0].split()[-1]
    slug = f"{year}-{slugify(first_family, 2)}-{slugify(title, 5)}"
    return slug, meta, body
