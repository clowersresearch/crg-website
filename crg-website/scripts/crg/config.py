"""Load config/site.yml, the single home of site-wide settings."""

from __future__ import annotations

import re
from pathlib import Path

import yaml

from crg.errors import CrgError

REQUIRED = ("group_name", "orcid", "github_org", "github_repo", "maintainers", "topics", "stale_after_months")
ORCID_RE = re.compile(r"^\d{4}-\d{4}-\d{4}-\d{3}[\dX]$")


def load(root: Path) -> dict:
    """Return the site settings. Refuses a missing file or missing keys."""
    path = Path(root) / "config" / "site.yml"
    if not path.is_file():
        raise CrgError(f"{path}: settings file not found")
    try:
        cfg = yaml.safe_load(path.read_text(encoding="utf-8")) or {}
    except yaml.YAMLError as exc:
        raise CrgError(f"{path}: not valid YAML: {exc}") from exc
    missing = [k for k in REQUIRED if k not in cfg]
    if missing:
        raise CrgError(f"{path}: missing settings: {', '.join(missing)}")
    if not ORCID_RE.match(str(cfg["orcid"])):
        raise CrgError(f"{path}: orcid '{cfg['orcid']}' is not in the form 0000-0000-0000-0000")
    if not isinstance(cfg["topics"], dict) or not cfg["topics"]:
        raise CrgError(f"{path}: topics must map slugs to labels")
    if not isinstance(cfg["maintainers"], list):
        raise CrgError(f"{path}: maintainers must be a list of GitHub usernames")
    return cfg
