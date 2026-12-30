import datetime as dt
import subprocess

from crg import config, frontmatter, reports, validate


def test_repository_content_is_valid():
    from conftest import REPO
    res = validate.run(REPO, config.load(REPO))
    assert res.errors == [], res.errors


def test_reserved_field_is_an_error(site):
    page = site / "publications/2023-kinlein-dynamic-traveling-wave/index.qmd"
    meta, b = frontmatter.read(page)
    meta["journal"] = meta.pop("venue")
    frontmatter.write(page, meta, b)
    errs = validate.run(site, config.load(site)).errors
    assert any("reserved by Quarto" in e for e in errs)


def test_listing_topics_must_match_config(site):
    cfg = config.load(site)
    cfg["topics"]["new-topic"] = "New"
    errs = validate.run(site, cfg).errors
    assert any("no research/new-topic" in e for e in errs)
    assert any("topic labels differ" in e for e in errs)


def test_unknown_topic(site):
    page = site / "software/ion-gym/index.qmd"
    meta, b = frontmatter.read(page)
    meta["topics"] = ["astrology"]
    frontmatter.write(page, meta, b)
    assert any("unknown topics" in e for e in validate.run(site, config.load(site)).errors)


def test_roster_lists_current_non_pi(site):
    page = site / "people/example-student/index.qmd"
    page.parent.mkdir(parents=True)
    frontmatter.write(page, {"title": "Example Student", "role": "Graduate student",
                             "status": "current", "start_year": 2025}, "Sample.\n")
    text = reports.roster(site, dt.date(2027, 1, 10))
    assert "Example Student (Graduate student, since 2025, 2 years)" in text
    assert "Clowers" not in text and "Greer" not in text


def test_stale_report(site):
    run = lambda *a, **k: subprocess.run(["git", *a], cwd=site, check=True, capture_output=True, **k)
    run("init", "-q")
    run("add", ".")
    run("-c", "user.name=t", "-c", "user.email=t@t", "commit", "-q", "-m", "old",
        env={"GIT_COMMITTER_DATE": "2020-01-01T00:00:00", "GIT_AUTHOR_DATE": "2020-01-01T00:00:00", "PATH": "/usr/bin:/bin"})
    text, n = reports.stale(site, dt.date(2026, 12, 1), 18)
    assert n > 0 and "`software/ion-gym/index.qmd` last edited 2020-01-01" in text
    assert "cullen-greer" not in text  # former members are not checked
