"""Command line for the website tools.

Exit status: 0 done, 1 refused or found errors (the message says why),
2 wrong usage. A command that finds work for a person (warnings, papers
added, stale pages) still exits 0 and says so in its output.
"""

from __future__ import annotations

import argparse
import datetime as dt
import json
import os
import sys
from pathlib import Path

from crg import config, github, issueforms, publications, reports, validate
from crg.errors import CrgError


def _emit(text: str, path: str | None) -> None:
    print(text)
    if path:
        Path(path).write_text(text, encoding="utf-8")


def _set_output(name: str, value: str) -> None:
    """Pass a value to later workflow steps when running in GitHub Actions."""
    target = os.environ.get("GITHUB_OUTPUT")
    if target:
        with open(target, "a", encoding="utf-8") as fh:
            fh.write(f"{name}={value}\n")


def cmd_validate(a, root, cfg):
    res = validate.run(root, cfg)
    _emit(res.markdown(), a.summary)
    return 1 if res.errors else 0


def cmd_add_doi(a, root, cfg):
    page = publications.add_doi(root, a.doi, "manual")
    print(f"created {page.relative_to(root)}; add topics and a TOC graphic")
    return 0


def cmd_sync_orcid(a, root, cfg):
    rep = publications.sync_orcid(root, cfg["orcid"])
    _emit(rep.markdown(f"ORCID check for {cfg['orcid']}"), a.summary)
    _set_output("added", str(len(rep.added)))
    _set_output("failed", str(len(rep.failed)))
    return 0


def cmd_process_queue(a, root, cfg):
    rep = publications.process_queue(root)
    _emit(rep.markdown("DOI queue"), a.summary)
    _set_output("added", str(len(rep.added)))
    _set_output("failed", str(len(rep.failed)))
    return 0


CHECK = {
    "news": "Read the headline, date and summary. A featured item shows on the home page until its feature_until date.",
    "member": "Check the name, role, start year and bio, and the photo if one was attached.",
    "alumni": "Check the name, role, end year, degree, thesis title and current position.",
    "departure": "Check the end year, degree, thesis title and next position. The person moves to Former members.",
    "publication": "Compare the title, authors, journal and year with the paper, and check the topics.",
    "toc": "Click the image file under Files changed to check it is the right graphic and is readable.",
    "remove": "Check that the files listed above are the ones you meant to remove.",
}


def cmd_from_issue(a, root, cfg):
    event = json.loads(Path(a.event).read_text(encoding="utf-8"))
    issue = event["issue"]
    n = issue["number"]
    result = issueforms.run(root, issue, os.environ.get("GITHUB_TOKEN"))
    lines = [f"Made from issue #{n}.", ""]
    if result.problems:
        lines += ["### Needs attention before merging", ""] + [f"- {p}" for p in result.problems] + [""]
    if result.notes:
        lines += ["### Notes", ""] + [f"- {p}" for p in result.notes] + [""]
    if result.changed:
        lines += ["### Files", ""] + [f"- `{p}`" for p in result.changed] + [""]
        lines += [
            "### To publish", "",
            "1. Wait for the **build** check below to pass. If it says *Expected, waiting for status* and never "
            "starts, close this pull request and reopen it.",
            f"2. Open **Files changed**. {CHECK.get(result.kind, '')}",
            "3. Merge. For your own submission, tick *Merge without waiting for requirements to be met*.",
            "4. The site updates about two minutes after merging, and the issue closes by itself.", "",
            "### To discard", "",
            f"Close this pull request without merging. Nothing changes on the site. Then close issue #{n}.", "",
            "Step-by-step help for every form: MAINTAINING.md in this repository.", "",
            f"Closes #{n}",
        ]
    _emit("\n".join(lines), a.summary)
    _set_output("changed", "true" if result.changed else "false")
    _set_output("problems", "true" if result.problems else "false")
    _set_output("title", result.title or f"Submission from issue #{n}")
    return 0 if result.changed else 1


def cmd_roster(a, root, cfg):
    _emit(reports.roster(root, dt.date.today()), a.summary)
    return 0


def cmd_stale(a, root, cfg):
    text, n = reports.stale(root, dt.date.today(), int(cfg["stale_after_months"]))
    _emit(text, a.summary)
    _set_output("stale", str(n))
    return 0


def cmd_ensure_issue(a, root, cfg):
    print(github.ensure_issue(a.title, a.body_file, a.label, cfg["maintainers"]))
    return 0


def main(argv: list[str] | None = None) -> int:
    p = argparse.ArgumentParser(prog="crg", description="Clowers Research Group website tools")
    p.add_argument("--root", default=".", help="repository root (default: current folder)")
    sub = p.add_subparsers(dest="command", required=True)

    s = sub.add_parser("validate", help="check every page; exit 1 on errors")
    s.add_argument("--summary", help="also write the report to this file")
    s.set_defaults(func=cmd_validate)

    s = sub.add_parser("add-doi", help="create a publication page from a DOI")
    s.add_argument("doi")
    s.set_defaults(func=cmd_add_doi)

    s = sub.add_parser("sync-orcid", help="add pages for DOIs on the ORCID record")
    s.add_argument("--summary")
    s.set_defaults(func=cmd_sync_orcid)

    s = sub.add_parser("process-queue", help="add pages for DOIs in publications/queue.txt")
    s.add_argument("--summary")
    s.set_defaults(func=cmd_process_queue)

    s = sub.add_parser("from-issue", help="turn an issue-form submission into page files")
    s.add_argument("--event", required=True, help="path to the GitHub event JSON")
    s.add_argument("--summary")
    s.set_defaults(func=cmd_from_issue)

    s = sub.add_parser("roster-report", help="list current members for review")
    s.add_argument("--summary")
    s.set_defaults(func=cmd_roster)

    s = sub.add_parser("stale-report", help="list pages not edited recently")
    s.add_argument("--summary")
    s.set_defaults(func=cmd_stale)

    s = sub.add_parser("ensure-issue", help="open a maintenance issue or comment on the open one")
    s.add_argument("--title", required=True)
    s.add_argument("--body-file", required=True)
    s.add_argument("--label", action="append", required=True)
    s.set_defaults(func=cmd_ensure_issue)

    a = p.parse_args(argv)
    root = Path(a.root).resolve()
    try:
        cfg = config.load(root)
        return a.func(a, root, cfg)
    except CrgError as exc:
        print(f"crg: {exc}", file=sys.stderr)
        if getattr(a, "summary", None):
            Path(a.summary).write_text(f"**Stopped:** {exc}\n", encoding="utf-8")
        return 1
