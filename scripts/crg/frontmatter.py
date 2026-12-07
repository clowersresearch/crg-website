"""Read and write the YAML header of a .qmd page."""

from __future__ import annotations

import re
import unicodedata
from pathlib import Path

import yaml

from crg.errors import FrontMatterError

_FENCE = "---"


def read(path: Path) -> tuple[dict, str]:
    """Return (header, body) for a page.

    Refuses a file that does not start with a ``---`` header block or whose
    header is not a YAML mapping.
    """
    text = Path(path).read_text(encoding="utf-8")
    lines = text.split("\n")
    if not lines or lines[0].strip() != _FENCE:
        raise FrontMatterError(f"{path}: file must start with a '---' header line")
    try:
        end = next(i for i in range(1, len(lines)) if lines[i].strip() == _FENCE)
    except StopIteration as exc:
        raise FrontMatterError(f"{path}: header has no closing '---' line") from exc
    try:
        meta = yaml.safe_load("\n".join(lines[1:end])) or {}
    except yaml.YAMLError as exc:
        raise FrontMatterError(f"{path}: header is not valid YAML: {exc}") from exc
    if not isinstance(meta, dict):
        raise FrontMatterError(f"{path}: header must be a set of 'key: value' lines")
    body = "\n".join(lines[end + 1:]).lstrip("\n")
    return meta, body


def dump(meta: dict, body: str) -> str:
    """Return page text for a header and body."""
    header = yaml.safe_dump(meta, sort_keys=False, allow_unicode=True, width=1000).strip()
    return f"{_FENCE}\n{header}\n{_FENCE}\n\n{body.strip()}\n"


def write(path: Path, meta: dict, body: str) -> None:
    """Write a page, creating its folder."""
    path = Path(path)
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(dump(meta, body), encoding="utf-8")


def slugify(text: str, max_words: int = 6) -> str:
    """Lower-case ASCII slug from the first ``max_words`` words of ``text``."""
    norm = unicodedata.normalize("NFKD", text).encode("ascii", "ignore").decode("ascii")
    words = re.findall(r"[a-z0-9]+", norm.lower())
    return "-".join(words[:max_words])
