"""Read the DOIs on a public ORCID record."""

from __future__ import annotations

from crg import net
from crg.crossref import normalize_doi
from crg.errors import CrgError


def fetch_works(orcid: str) -> dict:
    """Return the public works summary for an ORCID iD."""
    return net.get_json(f"https://pub.orcid.org/v3.0/{orcid}/works")


def dois(works: dict) -> list[tuple[str, str]]:
    """Return (doi, title) for every work on the record that has a DOI.

    Works without a DOI are skipped here and counted by ``without_doi`` so the
    caller can report them.
    """
    if "group" not in works:
        raise CrgError("ORCID answer has no 'group' list; the API format may have changed")
    out = []
    seen = set()
    for group in works["group"]:
        ids = ((group.get("external-ids") or {}).get("external-id")) or []
        doi = next((i.get("external-id-value") for i in ids if str(i.get("external-id-type")).lower() == "doi"), None)
        if not doi:
            continue
        doi = normalize_doi(doi)
        if doi in seen:
            continue
        seen.add(doi)
        summary = (group.get("work-summary") or [{}])[0]
        title = (((summary.get("title") or {}).get("title")) or {}).get("value", "")
        out.append((doi, title))
    return out


def without_doi(works: dict) -> list[str]:
    """Titles of works that carry no DOI and so cannot be added automatically."""
    titles = []
    for group in works.get("group", []):
        ids = ((group.get("external-ids") or {}).get("external-id")) or []
        if not any(str(i.get("external-id-type")).lower() == "doi" for i in ids):
            summary = (group.get("work-summary") or [{}])[0]
            titles.append((((summary.get("title") or {}).get("title")) or {}).get("value", "(untitled)"))
    return titles
