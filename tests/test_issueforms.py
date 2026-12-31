import pytest

from crg import frontmatter, issueforms, validate, config
from crg.errors import CrgError, NetworkError

PNG = b"\x89PNG\r\n\x1a\n" + b"0" * 20
IMG = "![photo](https://github.com/user-attachments/assets/1234-abcd)"


def body(**fields):
    return "\n\n".join(f"### {k}\n\n{v}" for k, v in fields.items())


def issue(label, text, number=7):
    return {"number": number, "labels": [{"name": "intake"}, {"name": label}], "body": text}


def test_parse_body_and_checkboxes():
    text = body(**{"Headline": "A", "Photo": "_No response_", "Feature on home page": "- [X] Feature this item\n- [ ] Other"})
    f = issueforms.parse_body(text)
    assert f == {"Headline": "A", "Photo": "", "Feature on home page": "- [X] Feature this item\n- [ ] Other"}
    assert issueforms.checked(f["Feature on home page"]) == ["Feature this item"]


def test_news_with_photo(site):
    text = body(**{"Headline": "Ada Example defends Ph.D.", "Date": "2027-05-01", "Summary": "Defended today.",
                   "Full text": "", "Photo": IMG, "Feature on home page": "- [x] Feature this item",
                   "Feature until": "2027-06-01"})
    res = issueforms.HANDLERS["news"](site, issueforms.parse_body(text), get=lambda url, h: PNG)
    assert res.problems == []
    meta, b = frontmatter.read(site / res.changed[-1])
    assert meta["featured"] is True and meta["feature_until"] == "2027-06-01" and meta["image"] == "featured.png"
    assert b.strip() == "Defended today."
    assert validate.run(site, config.load(site)).errors == []


def test_news_photo_failure_is_reported(site):
    def boom(url, h):
        raise NetworkError(f"{url}: server answered HTTP 404")
    text = body(**{"Headline": "Talk", "Date": "2027-05-02", "Summary": "S.", "Photo": IMG})
    res = issueforms.HANDLERS["news"](site, issueforms.parse_body(text), get=boom)
    assert len(res.changed) == 1
    assert "could not be downloaded" in res.problems[0] and "HTTP 404" in res.problems[0]


def test_news_rejects_bad_date(site):
    res = issueforms.HANDLERS["news"](site, issueforms.parse_body(body(Headline="X", Date="May 1", Summary="S.")))
    assert res.changed == [] and "YYYY-MM-DD" in res.problems[0]


def test_member_then_departure(site):
    text = body(**{"Full name": "Ada Example", "Role": "Graduate student", "Start year": "2026",
                   "Short bio": "Works on SLIM.", "GitHub username": "@adaex", "Photo": ""})
    res = issueforms.run(site, issue("intake:member", text))
    assert res.problems == [] and res.changed == ["people/ada-example/index.qmd"]
    meta, _ = frontmatter.read(site / res.changed[0])
    assert meta["github"] == "adaex" and meta["status"] == "current"

    dep = body(**{"Member": "Ada Example", "End year": "2031", "Degree earned": "Ph.D.",
                  "Thesis or dissertation title": "On SLIM", "Next position": "Scientist"})
    res = issueforms.run(site, issue("intake:departure", dep))
    assert res.problems == []
    meta, _ = frontmatter.read(site / "people/ada-example/index.qmd")
    assert (meta["status"], meta["end_year"], meta["degree"]) == ("alumni", 2031, "Ph.D.")
    assert validate.run(site, config.load(site)).errors == []


def test_former_member_added_directly(site):
    text = body(**{"Full name": "Ada Example", "Role": "Graduate student", "End year": "2019", "Degree earned": "Ph.D.",
                   "Start year": "2014", "Thesis or dissertation title": "Ions: A Study", "Thesis link": "https://example.org/t",
                   "Current position": "Scientist, Example Lab", "Short bio": "_No response_"})
    res = issueforms.run(site, issue("intake:alumni", text))
    assert res.problems == [] and res.changed == ["people/ada-example/index.qmd"]
    meta, text_out = frontmatter.read(site / "people/ada-example/index.qmd")
    assert (meta["status"], meta["degree"], meta["start_year"], meta["end_year"]) == ("alumni", "Ph.D.", 2014, 2019)
    assert "Dissertation: [Ions: A Study](https://example.org/t)." in text_out
    assert validate.run(site, config.load(site)).errors == []
    again = issueforms.run(site, issue("intake:alumni", text))
    assert again.changed == [] and "Member departure" in again.problems[0]


def test_former_postdoc_and_bad_years(site):
    base = {"Full name": "Grace Example", "Role": "Postdoctoral researcher", "End year": "2018", "Degree earned": "None"}
    bad = issueforms.run(site, issue("intake:alumni", body(**base, **{"Start year": "2020"})))
    assert bad.changed == [] and "after" in bad.problems[0]
    res = issueforms.run(site, issue("intake:alumni", body(**base)))
    meta, text_out = frontmatter.read(site / res.changed[0])
    assert "degree" not in meta and "Postdoctoral researcher until 2018." in text_out


def test_departure_unknown_person(site):
    res = issueforms.run(site, issue("intake:departure", body(Member="Nobody Here", **{"End year": "2030"})))
    assert res.changed == [] and "No person page matches" in res.problems[0]


def test_publication_form_sets_topics(site, fake_crossref):
    text = body(**{"DOI": "10.1016/j.chroma.2099.000001",
                   "Research topics": "- [x] Gas-Phase Ion Mobility and SLIM\n- [ ] Gas-Phase Hydrogen/Deuterium Exchange",
                   "Code link": "https://github.com/x/y", "TOC graphic": ""})
    res = issueforms.publication(site, issueforms.parse_body(text), fetch=fake_crossref)
    assert res.problems == []
    meta, _ = frontmatter.read(site / res.changed[0])
    assert meta["topics"] == ["ion-mobility-slim"] and meta["code"] == "https://github.com/x/y"


def test_issue_needs_one_intake_label(site):
    with pytest.raises(CrgError):
        issueforms.run(site, {"labels": [{"name": "intake"}], "body": ""})


TOC_DOI = "10.1016/j.chroma.2023.464207"
TOC_DIR = "publications/2023-kinlein-dynamic-traveling-wave"


def test_toc_graphic_pasted(site):
    text = body(**{"DOI": f"https://doi.org/{TOC_DOI}", "TOC graphic": IMG})
    res = issueforms.run(site, issue("intake:toc", text), get=lambda u, h: PNG)
    assert res.problems == []
    assert res.changed == [f"{TOC_DIR}/index.qmd", f"{TOC_DIR}/featured.png"]
    meta, _ = frontmatter.read(site / TOC_DIR / "index.qmd")
    assert meta["image"] == "featured.png"
    assert (site / TOC_DIR / "featured.png").read_bytes() == PNG
    assert validate.run(site, config.load(site)).errors == []


def test_toc_graphic_replaces_and_says_so(site):
    issueforms.run(site, issue("intake:toc", body(**{"DOI": TOC_DOI, "TOC graphic": IMG})), get=lambda u, h: PNG)
    res = issueforms.run(site, issue("intake:toc", body(**{"DOI": TOC_DOI, "TOC graphic": IMG})), get=lambda u, h: PNG)
    assert any("Replaces the earlier graphic" in n for n in res.notes)


def test_toc_graphic_needs_an_image(site):
    res = issueforms.run(site, issue("intake:toc", body(**{"DOI": TOC_DOI, "TOC graphic": "see attached"})))
    assert res.changed == [] and "No image found" in res.problems[0]


def test_toc_graphic_unknown_doi(site):
    res = issueforms.run(site, issue("intake:toc", body(**{"DOI": "10.9999/none", "TOC graphic": IMG})), get=lambda u, h: PNG)
    assert res.changed == [] and "No paper with DOI" in res.problems[0]


SITE = "https://clowersresearch.github.io/crg-website"


def remove_issue(link, reason="test", person_box=False):
    fields = {"Page link": link, "Reason": reason}
    if person_box:
        fields["People only"] = f"- [x] {issueforms.PERSON_FULL_REMOVAL}"
    return issue("intake:remove", body(**fields))


def test_remove_news_by_site_address(site):
    page = site / "news/2026-12-06-example-news/index.qmd"
    page.parent.mkdir(parents=True)
    frontmatter.write(page, {"title": "Example", "date": "2026-12-06", "description": "Sample."}, "Sample.\n")
    res = issueforms.run(site, remove_issue(f"{SITE}/news/2026-12-06-example-news/"))
    assert res.problems == [] and res.changed == ["news/2026-12-06-example-news/index.qmd"]
    assert not (site / "news/2026-12-06-example-news").exists()
    assert validate.run(site, config.load(site)).errors == []


def test_remove_paper_excludes_its_doi(site, fake_crossref):
    from crg import publications
    res = issueforms.run(site, remove_issue(f"{SITE}/{TOC_DIR}/index.html", reason="duplicate entry"))
    assert res.problems == [] and "publications/excluded.txt" in res.changed
    assert TOC_DOI in publications.excluded_dois(site)
    assert "duplicate entry" in (site / "publications/excluded.txt").read_text()
    with pytest.raises(CrgError, match="excluded.txt"):
        publications.add_doi(site, TOC_DOI, "manual", fake_crossref)


def test_remove_refuses_structure_and_unknown_pages(site):
    for link, msg in [(f"{SITE}/research/gas-phase-hdx/", "Research area"),
                      (f"{SITE}/news/", "section page itself"),
                      (f"{SITE}/join.html", "is not a page in"),
                      (f"{SITE}/news/does-not-exist/", "No page found")]:
        res = issueforms.run(site, remove_issue(link))
        assert res.changed == [] and msg in res.problems[0], (link, res.problems)


def test_remove_person_needs_the_box(site):
    res = issueforms.run(site, remove_issue("people/cullen-greer"))
    assert res.changed == [] and "Member departure" in res.problems[0]
    res = issueforms.run(site, remove_issue("people/cullen-greer", person_box=True))
    assert res.problems == [] and not (site / "people/cullen-greer").exists()


def test_remove_refuses_pi(site):
    res = issueforms.run(site, remove_issue("people/brian-clowers", person_box=True))
    assert res.changed == [] and "principal investigator" in res.problems[0]
