"""Check every content page before the site is built.

Errors stop the build. Warnings are listed for a person to act on but do not
stop it (for example a missing TOC graphic or an unconfirmed repository).
"""

from __future__ import annotations

import datetime as dt
import re
from dataclasses import dataclass, field
from pathlib import Path

from crg import frontmatter
from crg.crossref import DOI_RE
from crg.errors import FrontMatterError

ROLES = ("Principal investigator", "Postdoctoral researcher", "Graduate student",
         "Undergraduate researcher", "Staff", "Visiting researcher")
# Header names Quarto reserves for its own use; using them breaks rendering
# or changes behaviour without an error.
RESERVED = {"journal": "venue", "pages": "page_range", "aliases": "name_variants", "language": "stack"}
LISTING_PAGES = ("index.qmd", "hardware/index.qmd", "software/index.qmd", "publications/index.qmd")
REPO_RE = re.compile(r"^[A-Za-z0-9-]+/[A-Za-z0-9._-]+$")
URL_RE = re.compile(r"^https?://\S+$")


@dataclass
class Result:
    errors: list[str] = field(default_factory=list)
    warnings: list[str] = field(default_factory=list)

    def markdown(self) -> str:
        out = [f"## Site check: {len(self.errors)} errors, {len(self.warnings)} warnings", ""]
        if self.errors:
            out += ["### Errors (the site will not build until these are fixed)", ""]
            out += [f"- {e}" for e in self.errors] + [""]
        if self.warnings:
            out += ["### To do", ""]
            out += [f"- {w}" for w in self.warnings] + [""]
        return "\n".join(out)


def _is_date(v) -> bool:
    if isinstance(v, dt.date):
        return True
    try:
        dt.date.fromisoformat(str(v))
        return True
    except ValueError:
        return False


def _as_list(v) -> list:
    if v is None:
        return []
    return v if isinstance(v, list) else [v]


def _common(rel: str, meta: dict, res: Result) -> None:
    for bad, good in RESERVED.items():
        if bad in meta:
            res.errors.append(f"{rel}: field '{bad}' is reserved by Quarto; rename it to '{good}'")
    if not str(meta.get("title", "")).strip():
        res.errors.append(f"{rel}: 'title' is missing")
    if meta.get("example") is True:
        res.warnings.append(f"{rel}: example entry, delete once real content exists")


def _image(root: Path, page: Path, rel: str, meta: dict, res: Result) -> None:
    img = meta.get("image")
    if img and not (page.parent / str(img)).is_file():
        res.errors.append(f"{rel}: image '{img}' not found next to the page")
    for photo in _as_list(meta.get("photos")):
        if not (page.parent / str(photo)).is_file():
            res.errors.append(f"{rel}: photo '{photo}' not found next to the page")


def _topics(rel: str, meta: dict, topics: dict, res: Result, required: bool) -> None:
    vals = _as_list(meta.get("topics"))
    unknown = [t for t in vals if t not in topics]
    if unknown:
        res.errors.append(f"{rel}: unknown topics {unknown}; allowed: {list(topics)}")
    if required and not vals:
        res.warnings.append(f"{rel}: choose at least one topic")


def check_publication(root, page, rel, meta, topics, res, dois):
    for key in ("date", "year", "authors", "venue", "doi"):
        if meta.get(key) in (None, "", []):
            res.errors.append(f"{rel}: '{key}' is missing")
    if meta.get("date") and not _is_date(meta["date"]):
        res.errors.append(f"{rel}: 'date' must be YYYY-MM-DD")
    elif meta.get("date") and meta.get("year") and str(meta["date"])[:4] != str(meta["year"]):
        res.errors.append(f"{rel}: 'year' {meta['year']} does not match 'date' {meta['date']}")
    doi = str(meta.get("doi", "")).lower()
    if doi and not DOI_RE.fullmatch(doi):
        res.errors.append(f"{rel}: 'doi' {doi} is not a DOI")
    if doi in dois:
        res.errors.append(f"{rel}: DOI {doi} is also used by {dois[doi]}")
    dois[doi] = rel
    if not isinstance(meta.get("authors"), list):
        res.errors.append(f"{rel}: 'authors' must be a list, one name per entry")
    elif any("," in str(a) for a in meta["authors"]):
        res.errors.append(f"{rel}: author names must not contain commas (write 'Brian H. Clowers')")
    if "toc_status" in meta:
        res.errors.append(f"{rel}: 'toc_status' is no longer used; delete the line (the image field alone says whether a graphic exists)")
    if "featured" in meta and not isinstance(meta["featured"], bool):
        res.errors.append(f"{rel}: 'featured' must be true or false")
    for key in ("preprint", "pdf", "si", "code", "data", "app"):
        if meta.get(key) and not URL_RE.match(str(meta[key])):
            res.errors.append(f"{rel}: '{key}' must be a full https:// link")
    _topics(rel, meta, topics, res, required=True)
    _image(root, page, rel, meta, res)


def check_software(root, page, rel, meta, topics, res):
    repo = str(meta.get("repo", ""))
    if not REPO_RE.match(repo):
        res.errors.append(f"{rel}: 'repo' must be 'owner/name', got '{repo}'")
    if not isinstance(meta.get("repo_confirmed"), bool):
        res.errors.append(f"{rel}: 'repo_confirmed' must be true or false")
    elif meta["repo_confirmed"] is False:
        res.warnings.append(f"{rel}: repository address {repo} is unconfirmed")
    if not isinstance(meta.get("order"), int):
        res.errors.append(f"{rel}: 'order' must be a whole number")
    if not meta.get("description"):
        res.errors.append(f"{rel}: 'description' is missing")
    for key in ("app", "docs"):
        if meta.get(key) and not URL_RE.match(str(meta[key])):
            res.errors.append(f"{rel}: '{key}' must be a full https:// link")
    _topics(rel, meta, topics, res, required=True)


def check_hardware(root, page, rel, meta, topics, res):
    if meta.get("kind") not in (None, "repository"):
        res.errors.append(f"{rel}: 'kind' must be repository, or left out for an instrument")
    if meta.get("kind") == "repository":  # shown with the same cards as software
        check_software(root, page, rel, meta, topics, res)
        return
    if not meta.get("description"):
        res.errors.append(f"{rel}: 'description' is missing")
    _topics(rel, meta, topics, res, required=False)
    _image(root, page, rel, meta, res)


def check_person(root, page, rel, meta, res):
    if meta.get("role") not in ROLES:
        res.errors.append(f"{rel}: 'role' must be one of {list(ROLES)}")
    status = meta.get("status")
    if status not in ("current", "alumni"):
        res.errors.append(f"{rel}: 'status' must be current or alumni")
    if status == "alumni" and not isinstance(meta.get("end_year"), int):
        res.errors.append(f"{rel}: former members need 'end_year' as a year")
    if meta.get("verify") is True:
        res.warnings.append(f"{rel}: details came from public records; confirm them and remove 'verify: true'")
    _image(root, page, rel, meta, res)


def check_news(root, page, rel, meta, res):
    if not _is_date(meta.get("date", "")):
        res.errors.append(f"{rel}: 'date' must be YYYY-MM-DD")
    if not meta.get("description"):
        res.errors.append(f"{rel}: 'description' (one-sentence summary) is missing")
    if meta.get("featured") and not _is_date(meta.get("feature_until", "")):
        res.errors.append(f"{rel}: featured items need 'feature_until' as YYYY-MM-DD")
    _image(root, page, rel, meta, res)


def check_listing_topics(root: Path, topics: dict, res: Result) -> None:
    """Listing pages copy the topic labels into template-params; they must match config."""
    for rel in LISTING_PAGES:
        meta, _ = frontmatter.read(root / rel)
        listings = _as_list(meta.get("listing"))
        for lst in listings:
            params = (lst or {}).get("template-params") or {}
            if "topics" in params and params["topics"] != topics:
                res.errors.append(
                    f"{rel}: listing '{lst.get('id')}' topic labels differ from config/site.yml; copy them from there")


def check_forms(root: Path, topics: dict, res: Result) -> None:
    """Issue forms repeat the topic labels and roles; they must match the code and config."""
    import yaml
    forms = {".github/ISSUE_TEMPLATE/publication.yml": ("Research topics", sorted(topics.values())),
             ".github/ISSUE_TEMPLATE/member.yml": ("Role", sorted(r for r in ROLES if r != "Principal investigator")),
             ".github/ISSUE_TEMPLATE/former-member.yml": ("Role", sorted(r for r in ROLES if r != "Principal investigator"))}
    for rel, (label, expected) in forms.items():
        path = root / rel
        if not path.is_file():
            res.errors.append(f"{rel}: issue form not found")
            continue
        form = yaml.safe_load(path.read_text(encoding="utf-8"))
        item = next((b for b in form.get("body", []) if (b.get("attributes") or {}).get("label") == label), None)
        if item is None:
            res.errors.append(f"{rel}: field '{label}' not found")
            continue
        opts = item["attributes"].get("options", [])
        found = sorted(o["label"] if isinstance(o, dict) else o for o in opts)
        if found != expected:
            res.errors.append(f"{rel}: '{label}' options {found} must be {expected}")


def run(root: Path, cfg: dict) -> Result:
    root = Path(root)
    res = Result()
    topics = cfg["topics"]
    dois: dict[str, str] = {}
    sections = {
        "publications": lambda p, r, m: check_publication(root, p, r, m, topics, res, dois),
        "software": lambda p, r, m: check_software(root, p, r, m, topics, res),
        "hardware": lambda p, r, m: check_hardware(root, p, r, m, topics, res),
        "people": lambda p, r, m: check_person(root, p, r, m, res),
        "news": lambda p, r, m: check_news(root, p, r, m, res),
        "research": None,
    }
    research_topics = set()
    for section, check in sections.items():
        for page in sorted((root / section).glob("*/index.qmd")):
            if page.parent.name.startswith("_"):
                continue
            rel = page.relative_to(root).as_posix()
            try:
                meta, _ = frontmatter.read(page)
            except FrontMatterError as exc:
                res.errors.append(str(exc))
                continue
            _common(rel, meta, res)
            if section == "research":
                if meta.get("topic") != page.parent.name:
                    res.errors.append(f"{rel}: 'topic' must equal the folder name '{page.parent.name}'")
                research_topics.add(page.parent.name)
                _image(root, page, rel, meta, res)
            else:
                check(page, rel, meta)
    for slug in topics:
        if slug not in research_topics:
            res.errors.append(f"config/site.yml: topic '{slug}' has no research/{slug}/index.qmd page")
    for slug in research_topics - set(topics):
        res.errors.append(f"research/{slug}: folder is not listed under topics in config/site.yml")
    check_listing_topics(root, topics, res)
    check_forms(root, topics, res)
    if str(cfg.get("github_org", "")).startswith("REPLACE"):
        res.warnings.append("config/site.yml and _quarto.yml: replace REPLACE-WITH-ORG with the GitHub organization name")
    return res
