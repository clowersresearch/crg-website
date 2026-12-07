"""Open or update maintenance issues with the GitHub CLI (``gh``).

GitHub Actions runners have ``gh`` installed and authenticated through
``GH_TOKEN``. One open issue per title: a repeat report becomes a comment on
the open issue instead of a duplicate.
"""

from __future__ import annotations

import json
import subprocess

from crg.errors import CrgError


def _gh(args: list[str]) -> str:
    try:
        out = subprocess.run(["gh", *args], capture_output=True, text=True, check=True)
    except FileNotFoundError as exc:
        raise CrgError("the GitHub CLI 'gh' is not installed") from exc
    except subprocess.CalledProcessError as exc:
        raise CrgError(f"gh {' '.join(args[:2])} failed: {exc.stderr.strip()}") from exc
    return out.stdout


def find_open_issue(title: str, label: str) -> int | None:
    issues = json.loads(_gh(["issue", "list", "--state", "open", "--label", label,
                             "--limit", "200", "--json", "number,title"]))
    return next((i["number"] for i in issues if i["title"] == title), None)


def ensure_issue(title: str, body_file: str, labels: list[str], assignees: list[str]) -> str:
    """Create the issue, or comment on the open one with the same title. Returns what was done."""
    number = find_open_issue(title, labels[0])
    if number is not None:
        _gh(["issue", "comment", str(number), "--body-file", body_file])
        return f"commented on #{number}"
    args = ["issue", "create", "--title", title, "--body-file", body_file]
    for lab in labels:
        args += ["--label", lab]
    for who in assignees:
        args += ["--assignee", who]
    return "created " + _gh(args).strip()
