#!/usr/bin/env python3
"""Add new works from an ORCID record to _bibliography/papers.bib.

Only adds: existing entries are never changed or removed, so hand-edited
fields (pdf, selected, abstract, ...) and works that are not on ORCID stay.
A work counts as already present when its DOI or its title is in the file.
Works without a DOI are skipped, because there is no reliable BibTeX for them.

Usage: python3 bin/orcid_sync.py [--dry-run]
"""

import json
import re
import sys
import unicodedata
import urllib.error
import urllib.request
from pathlib import Path

ORCID_ID = "0000-0001-8579-824X"
BIB_PATH = Path(__file__).resolve().parent.parent / "_bibliography" / "papers.bib"
USER_AGENT = "personal-site-orcid-sync/1.0"
STOPWORDS = {"a", "an", "the", "of", "on", "in", "and", "de", "het", "een"}


def fetch(url, accept):
    req = urllib.request.Request(url, headers={"Accept": accept, "User-Agent": USER_AGENT})
    with urllib.request.urlopen(req, timeout=30) as resp:
        return resp.read().decode("utf-8")


def norm_title(title):
    title = unicodedata.normalize("NFKD", title)
    return re.sub(r"[^a-z0-9]", "", title.lower())


def ascii_word(text):
    text = unicodedata.normalize("NFKD", text).encode("ascii", "ignore").decode()
    return re.sub(r"[^a-z0-9]", "", text.lower())


def existing_index(bib):
    dois = {d.strip().lower() for d in re.findall(r"doi\s*=\s*[{\"]([^}\"]+)", bib, re.I)}
    dois |= {d.lower() for d in re.findall(r"doi\.org/([^\s},\"]+)", bib, re.I)}
    titles = set()
    for raw in re.findall(r"^\s*title\s*=\s*[{\"](.+?)[}\"],?\s*$", bib, re.I | re.M):
        titles.add(norm_title(raw))
    keys = set(re.findall(r"^@\w+\{([^,\s]+),", bib, re.M))
    return dois, titles, keys


def orcid_works():
    data = json.loads(fetch(f"https://pub.orcid.org/v3.0/{ORCID_ID}/works", "application/json"))
    for group in data.get("group", []):
        summary = group["work-summary"][0]
        ids = {e["external-id-type"]: e["external-id-value"] for e in group["external-ids"]["external-id"]}
        title = summary["title"]["title"]["value"]
        yield title, ids.get("doi", "").strip().lower()


def make_key(entry, title, keys):
    author = re.search(r"author\s*=\s*\{([^,}]+)", entry)
    last = ascii_word(author.group(1)) if author else "smits"
    year = re.search(r"year\s*=\s*\{?(\d{4})", entry)
    words = [ascii_word(w) for w in title.split()]
    first = next((w for w in words if w and w not in STOPWORDS), "work")
    key = base = f"{last}_{first}_{year.group(1) if year else 'nd'}"
    n = 1
    while key in keys:
        key = f"{base}-{n}"
        n += 1
    keys.add(key)
    return key


def main():
    dry_run = "--dry-run" in sys.argv
    bib = BIB_PATH.read_text(encoding="utf-8")
    dois, titles, keys = existing_index(bib)

    new_entries = []
    for title, doi in orcid_works():
        if (doi and doi in dois) or norm_title(title) in titles:
            continue
        if not doi:
            print(f"skip (no DOI): {title}")
            continue
        try:
            entry = fetch(f"https://doi.org/{doi}", "application/x-bibtex").strip()
        except urllib.error.URLError as err:
            print(f"skip (DOI lookup failed, {err}): {title}")
            continue
        if not entry.startswith("@"):
            print(f"skip (no BibTeX for DOI): {title}")
            continue
        # doi.org writes bare month macros (month=Jan); brace them so any
        # BibTeX parser reads them.
        entry = re.sub(r"month\s*=\s*([A-Za-z]+)", r"month={\1}", entry)
        key = make_key(entry, title, keys)
        entry = re.sub(r"^(@\w+\{)[^,]*,", lambda m: m.group(1) + key + ",", entry, count=1)
        new_entries.append(entry)
        dois.add(doi)
        titles.add(norm_title(title))
        print(f"add {key}: {title}")

    if not new_entries:
        print("No new works.")
        return
    if dry_run:
        print(f"Dry run: would add {len(new_entries)} works.")
        return
    BIB_PATH.write_text("\n\n".join(new_entries) + "\n\n" + bib, encoding="utf-8")
    print(f"Added {len(new_entries)} works to {BIB_PATH.name}.")


if __name__ == "__main__":
    main()
