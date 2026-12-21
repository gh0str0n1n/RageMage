"""Download Scryfall's Oracle Cards bulk file, only when Scryfall has a newer one."""

import gzip
import json
import shutil
import ssl
import urllib.request
from pathlib import Path

import certifi

BULK_INDEX_URL = "https://api.scryfall.com/bulk-data"
HEADERS = {"User-Agent": "ScryfallRedTop10/0.1", "Accept": "application/json"}
SSL_CONTEXT = ssl.create_default_context(cafile=certifi.where())

DATA_DIR = Path(__file__).resolve().parent.parent / "data"
CARDS_FILE = DATA_DIR / "oracle-cards.jsonl.gz"
META_FILE = DATA_DIR / "meta.json"


def _get_json(url):
    req = urllib.request.Request(url, headers=HEADERS)
    with urllib.request.urlopen(req, timeout=30, context=SSL_CONTEXT) as resp:
        return json.load(resp)


def _oracle_entry():
    index = _get_json(BULK_INDEX_URL)
    for entry in index["data"]:
        if entry["type"] == "oracle_cards":
            return entry
    raise RuntimeError("Scryfall bulk-data index has no oracle_cards entry")


def _local_updated_at():
    if META_FILE.exists() and CARDS_FILE.exists():
        return json.loads(META_FILE.read_text()).get("updated_at")
    return None


def refresh(force=False):
    """Make sure the local card file is current.

    Returns (updated_at, downloaded) where downloaded is True if a new file was fetched.
    """
    DATA_DIR.mkdir(parents=True, exist_ok=True)
    entry = _oracle_entry()
    remote = entry["updated_at"]
    if not force and _local_updated_at() == remote:
        return remote, False

    tmp = CARDS_FILE.with_suffix(".part")
    req = urllib.request.Request(entry["jsonl_download_uri"], headers=HEADERS)
    with urllib.request.urlopen(req, timeout=120, context=SSL_CONTEXT) as resp, open(tmp, "wb") as out:
        shutil.copyfileobj(resp, out)
    tmp.replace(CARDS_FILE)
    META_FILE.write_text(json.dumps({"updated_at": remote}))
    return remote, True


def iter_cards():
    """Yield one card dict per line of the local bulk file."""
    with gzip.open(CARDS_FILE, "rt", encoding="utf-8") as f:
        for line in f:
            line = line.strip()
            if line:
                yield json.loads(line)
