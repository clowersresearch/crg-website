import pytest

from crg import crossref, frontmatter, orcid, publications, validate, config
from crg.errors import CrgError
from conftest import load


def test_normalize_doi_forms():
    assert crossref.normalize_doi("https://doi.org/10.1021/ABC.123") == "10.1021/abc.123"
    assert crossref.normalize_doi("doi: 10.1016/j.chroma.2023.464207.") == "10.1016/j.chroma.2023.464207"
    with pytest.raises(CrgError):
        crossref.normalize_doi("not a doi")


def test_article_to_page():
    slug, meta, body = crossref.to_page(load("crossref_article.json")["message"], "orcid")
    assert slug == "2099-example-fixture-paper-on-traveling-wave"
    assert meta["title"] == "Fixture paper on traveling wave ion mobility"
    assert meta["date"] == "2099-03-05" and meta["year"] == 2099
    assert meta["authors"] == ["Ada Example", "Brian H. Clowers"]
    assert meta["venue"] == "Journal of Chromatography A"
    assert meta["page_range"] == "464999" and meta["topics"] == []
    assert body == "A fixture abstract with & entity."


def test_preprint_to_page():
    _, meta, body = crossref.to_page(load("crossref_preprint.json")["message"], "queue")
    assert meta["venue"] == "ChemRxiv" and meta["preprint_only"] is True
    assert body == ""


def test_orcid_dois_and_missing():
    works = load("orcid_works.json")
    assert [d for d, _ in orcid.dois(works)] == [
        "10.1016/j.chroma.2023.464207", "10.1016/j.chroma.2099.000001",
        "10.26434/chemrxiv-2099-abcde", "10.9999/fails"]
    assert orcid.without_doi(works) == ["Conference abstract without DOI"]


def test_sync_reports_every_doi(site, fake_crossref):
    rep = publications.sync_orcid(site, "0000-0002-5809-9379",
                                  fetch_works=lambda _: load("orcid_works.json"), fetch=fake_crossref)
    assert rep.present == ["10.1016/j.chroma.2023.464207"]
    assert [d for d, _ in rep.added] == ["10.1016/j.chroma.2099.000001", "10.26434/chemrxiv-2099-abcde"]
    assert [d for d, _ in rep.failed] == ["10.9999/fails"]
    assert "HTTP 404" in rep.failed[0][1]
    assert rep.no_doi == ["Conference abstract without DOI"]
    # Second run adds nothing.
    again = publications.sync_orcid(site, "x", fetch_works=lambda _: load("orcid_works.json"), fetch=fake_crossref)
    assert again.added == [] and len(again.present) == 3
    # New pages pass validation (topics missing is a warning, not an error).
    res = validate.run(site, config.load(site))
    assert res.errors == []
    assert any("choose at least one topic" in w for w in res.warnings)


def test_queue_keeps_failed_lines(site, fake_crossref):
    q = site / "publications" / "queue.txt"
    q.write_text("# comment\nhttps://doi.org/10.1016/j.chroma.2099.000001\n10.9999/fails\nnonsense\n")
    rep = publications.process_queue(site, fetch=fake_crossref)
    assert len(rep.added) == 1 and len(rep.failed) == 2
    assert q.read_text() == "# comment\n10.9999/fails\nnonsense\n"


def test_add_doi_refuses_duplicate(site, fake_crossref):
    with pytest.raises(CrgError, match="already on the site"):
        publications.add_doi(site, "10.1016/j.chroma.2023.464207", "manual", fake_crossref)


def test_sync_refuses_empty_record(site, fake_crossref):
    with pytest.raises(CrgError, match="lists no public works"):
        publications.sync_orcid(site, "0000-0002-5809-9379",
                                fetch_works=lambda _: {"group": []}, fetch=fake_crossref)


def test_title_trailing_period_removed():
    msg = load("crossref_article.json")["message"]
    msg = dict(msg, title=["A title ending with a period."])
    assert crossref.to_page(msg, "orcid")[1]["title"] == "A title ending with a period"


def test_doi_less_duplicates_are_not_reported_as_missing():
    works = load("orcid_works.json")
    works["group"].append({"external-ids": {"external-id": []},
                           "work-summary": [{"title": {"title": {"value": "FIXTURE PAPER"}}}]})
    assert orcid.without_doi(works) == ["Conference abstract without DOI"]
    assert orcid.duplicates(works) == 1


def test_same_slug_different_doi_gets_suffix(site, fake_crossref):
    first = publications.add_doi(site, "10.1016/j.chroma.2099.000001", "manual", fake_crossref)
    twin = dict(load("crossref_article.json")["message"], DOI="10.1101/2099.12.31.999")
    second = publications.add_doi(site, "10.1101/2099.12.31.999", "manual", lambda d: twin)
    assert second.parent.name == first.parent.name + "-2099-12-31-999"


def test_sync_skips_excluded(site, fake_crossref):
    publications.exclude_doi(site, "https://doi.org/10.26434/chemrxiv-2099-abcde", "not ours")
    rep = publications.sync_orcid(site, "0000-0002-5809-9379",
                                  fetch_works=lambda _: load("orcid_works.json"), fetch=fake_crossref)
    assert rep.excluded == ["10.26434/chemrxiv-2099-abcde"]
    assert "10.26434/chemrxiv-2099-abcde" not in [d for d, _ in rep.added]
    assert "Skipped, listed in publications/excluded.txt: 1" in rep.markdown("x")


def test_bad_line_in_excluded_is_refused(site):
    (site / "publications/excluded.txt").write_text("not a doi\n")
    with pytest.raises(CrgError, match="excluded.txt line 1"):
        publications.excluded_dois(site)
