"""Turn a submitted GitHub issue form into page files.

GitHub writes a form submission into the issue body as a sequence of
``### Field label`` headings, each followed by the answer. Empty answers are
written as ``_No response_``. Checkbox answers are ``- [x] option`` lines.

Every problem that stops part of a submission is returned in
``Intake.problems`` so the workflow can post it. Nothing is skipped silently.
"""

from __future__ import annotations

import datetime as dt
import re
from dataclasses import dataclass, field
from pathlib import Path
from typing import Callable

from crg import crossref, frontmatter, net, publications
from crg.errors import CrgError, NetworkError
from crg.validate import ROLES

NO_RESPONSE = "_No response_"
_IMG_MD = re.compile(r"!\[[^\]]*\]\((https://[^)\s]+)\)")
_IMG_HTML = re.compile(r"<img[^>]+src=\"(https://[^\"]+)\"", re.IGNORECASE)
_IMG_HOSTS = ("https://github.com/user-attachments/", "https://user-images.githubusercontent.com/",
              "https://private-user-images.githubusercontent.com/")
_EXT = {b"\x89PNG": ".png", b"\xff\xd8\xff": ".jpg", b"RIFF": ".webp", b"GIF8": ".gif"}

LABEL_KINDS = {"intake:news": "news", "intake:member": "member",
               "intake:departure": "departure", "intake:publication": "publication",
               "intake:toc": "toc"}


@dataclass
class Intake:
    kind: str
    changed: list[str] = field(default_factory=list)   # repo-relative paths written
    problems: list[str] = field(default_factory=list)  # each needs a person's attention
    title: str = ""                                    # pull request title


def parse_body(body: str) -> dict[str, str]:
    """Return {field label: answer} from an issue-form body."""
    fields: dict[str, str] = {}
    current = None
    buf: list[str] = []
    for line in (body or "").replace("\r\n", "\n").split("\n"):
        m = re.match(r"^###\s+(.+?)\s*$", line)
        if m:
            if current is not None:
                fields[current] = "\n".join(buf).strip()
            current, buf = m.group(1), []
        elif current is not None:
            buf.append(line)
    if current is not None:
        fields[current] = "\n".join(buf).strip()
    return {k: ("" if v == NO_RESPONSE else v) for k, v in fields.items()}


def checked(answer: str) -> list[str]:
    """Options ticked in a checkbox answer."""
    return [m.group(1).strip() for m in re.finditer(r"^- \[[xX]\]\s+(.+)$", answer or "", re.MULTILINE)]


def image_urls(answer: str) -> list[str]:
    urls = _IMG_MD.findall(answer or "") + _IMG_HTML.findall(answer or "")
    return [u for u in urls if u.startswith(_IMG_HOSTS)]


def download_image(url: str, dest_stem: Path, token: str | None,
                   get: Callable[..., bytes] = net.get_bytes) -> Path:
    """Save an attachment next to a page. Refuses non-image content."""
    headers = {"Authorization": f"Bearer {token}"} if token else {}
    data = get(url, headers)
    ext = next((e for sig, e in _EXT.items() if data.startswith(sig)), None)
    if ext is None:
        raise CrgError(f"{url}: downloaded file is not a PNG, JPEG, WebP or GIF image")
    path = dest_stem.with_suffix(ext)
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_bytes(data)
    return path


def _require(fields: dict, label: str, problems: list[str]) -> str:
    val = fields.get(label, "").strip()
    if not val:
        problems.append(f"'{label}' is required but was left empty")
    return val


def _date(val: str, label: str, problems: list[str]) -> str:
    try:
        return dt.date.fromisoformat(val.strip()).isoformat()
    except ValueError:
        problems.append(f"'{label}' must be a date written as YYYY-MM-DD, got '{val}'")
        return ""


def _photo(root: Path, page_dir: Path, answer: str, token, get, intake: Intake, meta: dict) -> None:
    urls = image_urls(answer)
    if answer.strip() and not urls:
        intake.problems.append("The photo field has text but no attached image. Add the photo to this pull request.")
    if not urls:
        return
    try:
        path = download_image(urls[0], page_dir / "featured", token, get)
    except (CrgError, NetworkError) as exc:
        intake.problems.append(f"The photo could not be downloaded ({exc}). Add it to this pull request as "
                               f"{page_dir.relative_to(root).as_posix()}/featured.jpg and set 'image: featured.jpg'.")
        return
    meta["image"] = path.name
    intake.changed.append(path.relative_to(root).as_posix())


def news(root: Path, fields: dict, token=None, get=net.get_bytes) -> Intake:
    out = Intake("news")
    headline = _require(fields, "Headline", out.problems)
    date = _date(_require(fields, "Date", out.problems), "Date", out.problems)
    summary = _require(fields, "Summary", out.problems)
    if out.problems:
        return out
    meta = {"title": headline, "date": date, "description": summary}
    if checked(fields.get("Feature on home page", "")):
        until = fields.get("Feature until", "").strip()
        if not until:
            until = (dt.date.fromisoformat(date) + dt.timedelta(days=30)).isoformat()
            out.problems.append(f"No 'Feature until' date given; set to {until} (30 days). Edit if needed.")
        meta["featured"] = True
        meta["feature_until"] = _date(until, "Feature until", out.problems)
    page_dir = Path(root) / "news" / f"{date}-{frontmatter.slugify(headline, 6)}"
    if page_dir.exists():
        out.problems.append(f"{page_dir.relative_to(root)} already exists; change the headline or date")
        return out
    _photo(root, page_dir, fields.get("Photo", ""), token, get, out, meta)
    body = fields.get("Full text", "").strip() or summary
    frontmatter.write(page_dir / "index.qmd", meta, body)
    out.changed.append((page_dir / "index.qmd").relative_to(root).as_posix())
    out.title = f"News: {headline}"
    return out


def member(root: Path, fields: dict, token=None, get=net.get_bytes) -> Intake:
    out = Intake("member")
    name = _require(fields, "Full name", out.problems)
    role = _require(fields, "Role", out.problems)
    start = _require(fields, "Start year", out.problems)
    if role and role not in ROLES:
        out.problems.append(f"'Role' must be one of {list(ROLES)}, got '{role}'")
    if start and not re.fullmatch(r"(19|20)\d\d", start):
        out.problems.append(f"'Start year' must be a four-digit year, got '{start}'")
    if out.problems:
        return out
    page_dir = Path(root) / "people" / frontmatter.slugify(name, 4)
    if page_dir.exists():
        out.problems.append(f"{page_dir.relative_to(root)} already exists; edit that page instead")
        return out
    meta = {"title": name, "role": role, "status": "current", "start_year": int(start)}
    for label, key in (("Email", "email"), ("GitHub username", "github"), ("ORCID iD", "orcid")):
        if fields.get(label, "").strip():
            meta[key] = fields[label].strip().lstrip("@")
    _photo(root, page_dir, fields.get("Photo", ""), token, get, out, meta)
    body = fields.get("Short bio", "").strip() or "[Short bio to add.]"
    frontmatter.write(page_dir / "index.qmd", meta, body)
    out.changed.append((page_dir / "index.qmd").relative_to(root).as_posix())
    out.title = f"New member: {name}"
    return out


def find_person(root: Path, who: str) -> Path:
    """Find a person page by folder name or exact displayed name. Refuses if none or several match."""
    who = who.strip()
    people = sorted((Path(root) / "people").glob("*/index.qmd"))
    by_slug = [p for p in people if p.parent.name == who.lower()]
    if by_slug:
        return by_slug[0]
    by_name = [p for p in people if str(frontmatter.read(p)[0].get("title", "")).strip().lower() == who.lower()]
    if len(by_name) == 1:
        return by_name[0]
    if not by_name:
        raise CrgError(f"No person page matches '{who}'. Use the name exactly as shown on the People page.")
    raise CrgError(f"Several people match '{who}': {[p.parent.name for p in by_name]}. Use the folder name.")


def departure(root: Path, fields: dict, token=None, get=net.get_bytes) -> Intake:
    out = Intake("departure")
    who = _require(fields, "Member", out.problems)
    end = _require(fields, "End year", out.problems)
    if end and not re.fullmatch(r"(19|20)\d\d", end):
        out.problems.append(f"'End year' must be a four-digit year, got '{end}'")
    if out.problems:
        return out
    try:
        page = find_person(root, who)
    except CrgError as exc:
        out.problems.append(str(exc))
        return out
    meta, body = frontmatter.read(page)
    meta["status"] = "alumni"
    meta["end_year"] = int(end)
    degree = fields.get("Degree earned", "").strip()
    if degree and degree != "None":
        meta["degree"] = degree
    for label, key in (("Thesis or dissertation title", "thesis"), ("Thesis link", "thesis_link"),
                       ("Next position", "next_position")):
        if fields.get(label, "").strip():
            meta[key] = fields[label].strip()
    frontmatter.write(page, meta, body)
    out.changed.append(page.relative_to(root).as_posix())
    out.title = f"Departure: {meta.get('title', who)}"
    return out


def publication(root: Path, fields: dict, token=None, get=net.get_bytes, fetch=None) -> Intake:
    out = Intake("publication")
    raw = _require(fields, "DOI", out.problems)
    if out.problems:
        return out
    try:
        page = publications.add_doi(root, raw, "form", fetch) if fetch else publications.add_doi(root, raw, "form")
    except (CrgError, NetworkError) as exc:
        out.problems.append(str(exc))
        return out
    meta, body = frontmatter.read(page)
    topics_by_label = {v: k for k, v in _topic_labels(root).items()}
    meta["topics"] = [topics_by_label[t] for t in checked(fields.get("Research topics", "")) if t in topics_by_label]
    for label, key in (("Preprint link", "preprint"), ("Code link", "code"), ("Data link", "data"), ("App link", "app")):
        if fields.get(label, "").strip():
            meta[key] = fields[label].strip()
    _photo(root, page.parent, fields.get("TOC graphic", ""), token, get, out, meta)
    frontmatter.write(page, meta, body)
    out.changed.insert(0, page.relative_to(root).as_posix())
    out.title = f"Publication: {meta['title'][:80]}"
    return out


def toc(root: Path, fields: dict, token=None, get=net.get_bytes) -> Intake:
    """Attach a pasted or dragged graphical abstract to an existing paper."""
    out = Intake("toc")
    raw = _require(fields, "DOI", out.problems)
    answer = fields.get("TOC graphic", "")
    if not image_urls(answer):
        out.problems.append("No image found in 'TOC graphic'. Paste a screenshot (Cmd+V) or drag an image into the box.")
    if out.problems:
        return out
    try:
        doi = crossref.normalize_doi(raw)
    except CrgError as exc:
        out.problems.append(str(exc))
        return out
    page = publications.existing_dois(root).get(doi)
    if page is None:
        out.problems.append(f"No paper with DOI {doi} is on the site. Add the paper first with the Add publication form.")
        return out
    meta, body = frontmatter.read(page)
    old = meta.get("image")
    before = len(out.changed)
    _photo(root, page.parent, answer, token, get, out, meta)
    if len(out.changed) == before:
        return out  # download failed; _photo recorded why
    if old and old != meta["image"] and (page.parent / str(old)).is_file():
        (page.parent / str(old)).unlink()
        out.changed.append((page.parent / str(old)).relative_to(root).as_posix())
    if old:
        out.problems.append(f"Replaced the earlier graphic ({old}). Check the new one before merging.")
    frontmatter.write(page, meta, body)
    out.changed.insert(0, page.relative_to(root).as_posix())
    out.title = f"TOC graphic: {str(meta.get('title', doi))[:80]}"
    return out


def _topic_labels(root: Path) -> dict:
    from crg import config
    return config.load(root)["topics"]


HANDLERS = {"news": news, "member": member, "departure": departure, "publication": publication, "toc": toc}


def kind_from_labels(labels: list[str]) -> str:
    kinds = {LABEL_KINDS[l] for l in labels if l in LABEL_KINDS}
    if len(kinds) != 1:
        raise CrgError(f"Issue must carry exactly one of {list(LABEL_KINDS)}; it has {labels}")
    return kinds.pop()


def run(root: Path, issue: dict, token: str | None = None, get=net.get_bytes) -> Intake:
    """Process an issue (the ``issue`` object of a GitHub event)."""
    labels = [l["name"] if isinstance(l, dict) else str(l) for l in issue.get("labels", [])]
    kind = kind_from_labels(labels)
    return HANDLERS[kind](Path(root), parse_body(issue.get("body", "")), token, get)
