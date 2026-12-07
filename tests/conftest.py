import json
import shutil
from pathlib import Path

import pytest

from crg.errors import NetworkError

REPO = Path(__file__).resolve().parents[1]
FIX = Path(__file__).resolve().parent / "fixtures"


@pytest.fixture
def site(tmp_path):
    """A copy of the repository content to change freely."""
    dest = tmp_path / "site"
    shutil.copytree(REPO, dest, ignore=shutil.ignore_patterns(".git", "_site", ".quarto", "__pycache__", "tests"))
    return dest


def load(name):
    return json.loads((FIX / name).read_text())


@pytest.fixture
def fake_crossref():
    """Crossref stand-in: known fixture DOIs answer, anything else fails like the network would."""
    records = {
        "10.1016/j.chroma.2099.000001": load("crossref_article.json")["message"],
        "10.26434/chemrxiv-2099-abcde": load("crossref_preprint.json")["message"],
    }

    def fetch(doi):
        if doi not in records:
            raise NetworkError(f"https://api.crossref.org/works/{doi}: server answered HTTP 404")
        return records[doi]
    return fetch
