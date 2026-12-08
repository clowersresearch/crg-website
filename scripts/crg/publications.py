"""Add publication pages from DOIs, the ORCID record and the queue file."""

from __future__ import annotations

import re
from dataclasses import dataclass, field
from pathlib import Path
from typing import Callable

from crg import crossref, frontmatter, orcid
from crg.errors import CrgError, NetworkError

QUEUE = Path("publications") / "queue.txt"
EXCLUDED = Path("publications") / "excluded.txt"


@dataclass
class Report:
    """What a sync or queue run did. Every DOI ends up in exactly one list."""

    added: list[tuple[str, str]] = field(default_factory=list)      # (doi, folder)
    present: list[str] = field(default_factory=list)                # DOIs already on the site
    failed: list[tuple[str, str]] = field(default_factory=list)     # (doi or line, reason)
    no_doi: list[str] = field(default_factory=list)                 # ORCID works without a DOI
    excluded: list[str] = field(default_factory=list)               # DOIs listed in publications/excluded.txt
    orcid_duplicates: int = 0                                       # DOI-less copies of works that have a DOI

    def markdown(self, heading: str) -> str:
        lines = [f"## {heading}", ""]
        lines.append(f"- Added: {len(self.added)}")
        lines.append(f"- Already on the site: {len(self.present)}")
        lines.append(f"- Could not be added: {len(self.failed)}")
        if self.excluded:
            lines.append(f"- Skipped, listed in publications/excluded.txt: {len(self.excluded)}")
        if self.no_doi:
            lines.append(f"- On ORCID without a DOI (add by hand if wanted): {len(self.no_doi)}")
        if self.orcid_duplicates:
            lines.append(f"- DOI-less duplicate entries on ORCID (ignored; can be deleted on ORCID): {self.orcid_duplicates}")
        if self.added:
            lines += ["", "### Added (each needs topics and a TOC graphic)", ""]
            lines += [f"- [ ] `{folder}` ({doi})" for doi, folder in self.added]
        if self.failed:
            lines += ["", "### Could not be added", ""]
            lines += [f"- {doi}: {reason}" for doi, reason in self.failed]
        if self.no_doi:
            lines += ["", "### On ORCID without a DOI", ""]
            lines += [f"- {t}" for t in self.no_doi]
        return "\n".join(lines) + "\n"


def excluded_dois(root: Path) -> set[str]:
    """DOIs in publications/excluded.txt. Refuses a line that is not a DOI."""
    path = Path(root) / EXCLUDED
    if not path.exists():
        return set()
    out = set()
    for n, line in enumerate(path.read_text(encoding="utf-8").splitlines(), 1):
        text = line.strip()
        if text and not text.startswith("#"):
            try:
                out.add(crossref.normalize_doi(text))
            except CrgError as exc:
                raise CrgError(f"{EXCLUDED} line {n}: {exc}") from exc
    return out


def exclude_doi(root: Path, doi: str, reason: str) -> None:
    """Add a DOI to publications/excluded.txt with a dated comment."""
    import datetime as dt
    path = Path(root) / EXCLUDED
    doi = crossref.normalize_doi(doi)
    if doi in excluded_dois(root):
        return
    text = path.read_text(encoding="utf-8") if path.exists() else ""
    if text and not text.endswith("\n"):
        text += "\n"
    note = " ".join(reason.split())[:120] or "no reason given"
    text += f"# removed {dt.date.today().isoformat()}: {note}\n{doi}\n"
    path.write_text(text, encoding="utf-8")


def existing_dois(root: Path) -> dict[str, Path]:
    """Map every DOI already on the site to its page."""
    found = {}
    for page in sorted((Path(root) / "publications").glob("*/index.qmd")):
        meta, _ = frontmatter.read(page)
        if meta.get("doi"):
            found[crossref.normalize_doi(str(meta["doi"]))] = page
    return found


def add_doi(root: Path, doi: str, source: str, fetch: Callable[[str], dict] = crossref.fetch) -> Path:
    """Create the page for one DOI. Refuses if the DOI or the folder already exists."""
    doi = crossref.normalize_doi(doi)
    if doi in existing_dois(root):
        raise CrgError(f"{doi} is already on the site")
    if doi in excluded_dois(root):
        raise CrgError(f"{doi} is listed in {EXCLUDED} (it was removed from the site); delete that line to allow it")
    slug, meta, body = crossref.to_page(fetch(doi), source)
    page = Path(root) / "publications" / slug / "index.qmd"
    if page.exists():
        # Same year, first author and opening words, different DOI: usually a
        # preprint and its journal version. Keep both, told apart by the DOI's end.
        tail = re.sub(r"[^a-z0-9]+", "-", doi.split("/")[-1].lower()).strip("-")[-20:]
        page = page.parent.with_name(f"{slug}-{tail}") / "index.qmd"
        if page.exists():
            raise CrgError(f"{page.parent} already exists with a different DOI; rename one of them")
    frontmatter.write(page, meta, body)
    return page


def _add_many(root: Path, dois: list[str], source: str, fetch, report: Report) -> None:
    have = existing_dois(root)
    skip = excluded_dois(root)
    for doi in dois:
        if doi in have:
            report.present.append(doi)
            continue
        if doi in skip:
            report.excluded.append(doi)
            continue
        try:
            page = add_doi(root, doi, source, fetch)
        except (CrgError, NetworkError) as exc:
            report.failed.append((doi, str(exc)))
            continue
        have[doi] = page
        report.added.append((doi, page.parent.relative_to(root).as_posix()))


def sync_orcid(root: Path, orcid_id: str,
               fetch_works: Callable[[str], dict] = orcid.fetch_works,
               fetch: Callable[[str], dict] = crossref.fetch) -> Report:
    """Add a page for every DOI on the ORCID record that the site lacks."""
    works = fetch_works(orcid_id)
    if not works.get("group"):
        raise CrgError(
            f"The ORCID record {orcid_id} lists no public works, so nothing could be checked. "
            f"Open https://orcid.org/{orcid_id} while signed out: works must be visible to 'Everyone' "
            "for the public API to see them.")
    report = Report(no_doi=orcid.without_doi(works), orcid_duplicates=orcid.duplicates(works))
    _add_many(root, [d for d, _ in orcid.dois(works)], "orcid", fetch, report)
    return report


def process_queue(root: Path, fetch: Callable[[str], dict] = crossref.fetch) -> Report:
    """Add pages for the DOIs in publications/queue.txt.

    Processed lines are removed. Lines that failed stay in the file so they
    are retried, and the reason is in the report.
    """
    qpath = Path(root) / QUEUE
    lines = qpath.read_text(encoding="utf-8").splitlines() if qpath.exists() else []
    report = Report()
    keep = []
    for line in lines:
        text = line.strip()
        if not text or text.startswith("#"):
            keep.append(line)
            continue
        try:
            doi = crossref.normalize_doi(text)
        except CrgError as exc:
            report.failed.append((text, str(exc)))
            keep.append(line)
            continue
        before = len(report.failed)
        _add_many(root, [doi], "queue", fetch, report)
        if len(report.failed) > before:
            keep.append(line)
    if lines:
        qpath.write_text("\n".join(keep) + "\n", encoding="utf-8")
    return report
