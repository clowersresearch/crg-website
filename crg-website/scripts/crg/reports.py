"""Roster and stale-page reports for the scheduled maintenance issues."""

from __future__ import annotations

import datetime as dt
import subprocess
from pathlib import Path

from crg import frontmatter
from crg.errors import CrgError

STALE_SECTIONS = ("research", "software", "hardware", "people")
STALE_PAGES = ("index.qmd", "join.qmd", "_join-section.qmd")


def roster(root: Path, today: dt.date) -> str:
    """List current members so a person can confirm each is still in the group."""
    rows = []
    for page in sorted((Path(root) / "people").glob("*/index.qmd")):
        meta, _ = frontmatter.read(page)
        if meta.get("status") != "current" or meta.get("role") == "Principal investigator":
            continue
        start = meta.get("start_year")
        years = f"{today.year - int(start)} years" if isinstance(start, int) else "start year not set"
        rows.append(f"- [ ] {meta.get('title')} ({meta.get('role')}, since {start or '?'}, {years}) "
                    f"`{page.parent.relative_to(root).as_posix()}`")
    head = ("## Roster review\n\nTick each person who is still in the group. For anyone who has left, "
            "open a **Member departure** issue. Close this issue when done.\n\n")
    return head + ("\n".join(rows) if rows else "No current members other than the PI are listed.") + "\n"


def last_commit_date(root: Path, rel: str) -> dt.date | None:
    """Date of the last commit touching a file, or None if it has never been committed."""
    try:
        out = subprocess.run(["git", "log", "-1", "--format=%cs", "--", rel], cwd=root,
                             capture_output=True, text=True, check=True).stdout.strip()
    except FileNotFoundError as exc:
        raise CrgError("git is not installed; the stale-page report needs it") from exc
    except subprocess.CalledProcessError as exc:
        raise CrgError(f"git log failed in {root}: {exc.stderr.strip()}") from exc
    return dt.date.fromisoformat(out) if out else None


def stale(root: Path, today: dt.date, months: int) -> tuple[str, int]:
    """Return (report, number of stale pages) for pages not edited in ``months`` months."""
    root = Path(root)
    cutoff = today - dt.timedelta(days=round(months * 30.44))
    pages = [root / p for p in STALE_PAGES if (root / p).is_file()]
    for sec in STALE_SECTIONS:
        pages += sorted((root / sec).glob("*/index.qmd"))
    old, never = [], []
    for page in pages:
        rel = page.relative_to(root).as_posix()
        if rel.startswith("people/"):
            meta, _ = frontmatter.read(page)
            if meta.get("status") != "current":
                continue
        when = last_commit_date(root, rel)
        if when is None:
            never.append(rel)
        elif when < cutoff:
            old.append((when, rel))
    lines = [f"## Pages not edited since {cutoff.isoformat()}", "",
             "Check each page is still accurate. Editing it (even a small fix) clears it from the next report.", ""]
    lines += [f"- [ ] `{rel}` last edited {when.isoformat()}" for when, rel in sorted(old)] or ["None."]
    if never:
        lines += ["", "### Never committed (new or untracked)", ""] + [f"- `{r}`" for r in never]
    return "\n".join(lines) + "\n", len(old)
