"""Builds index.json, the catalog Recolle reads, from cards/ and revoked.json.

    python3 tools/catalog.py check    every card is right; writes nothing
    python3 tools/catalog.py build    the same, then writes index.json

For each card, the code it names is downloaded and its fingerprint compared. What the module says
of itself is read in its manifest. Its code is never run. Needs PyYAML.
"""

import gzip
import hashlib
import io
import json
import re
import sys
import tarfile
import urllib.request
from pathlib import Path, PurePosixPath

import yaml

ROOT = Path(__file__).resolve().parent.parent
ARCHIVE = "https://codeload.github.com/{}/tar.gz/{}"
# The limits of Recolle (core/catalog.py): past them it refuses to install.
MAX_DOWNLOAD, MAX_CONTENTS, MAX_FILES = 5 << 20, 20 << 20, 1000
MAX_MANIFEST = 200_000
PART = r"(?!\.{1,2}(?:/|$))[A-Za-z0-9._-]+"
CARD = {
    "id": r"[a-z][a-z0-9_-]{0,63}",
    "version": r"\d+\.\d+\.\d+",
    "author": r"[^\x00-\x1f]{1,100}",
    "licence": r"[A-Za-z0-9][A-Za-z0-9.+ ()-]{0,99}",
    "repository": r"https://github\.com/[A-Za-z0-9][A-Za-z0-9-]{0,38}/(?!\.{1,2}$)[A-Za-z0-9._-]{1,100}",
    "commit": r"[0-9a-f]{40}",
    "sha256": r"[0-9a-f]{64}",
    "path": rf"(?=.{{1,200}}$){PART}(?:/{PART})*",
}


class Refused(Exception):
    """Why a card is not accepted."""


def need(condition, why):
    if not condition:
        raise Refused(why)


def read_card(file):
    card = json.loads(file.read_text())
    need(isinstance(card, dict), "a card is an object")
    need(set(card) | {"path"} == set(CARD), f"the fields are {', '.join(CARD)} (path is optional)")
    for name, value in card.items():
        need(isinstance(value, str) and re.fullmatch(CARD[name], value), f"{name} is not valid")
    need(card["id"] == file.stem, "the file must be named after the id")
    need(card["licence"] != "NOASSERTION", "the licence must be chosen")
    return card


def download(card):
    url = ARCHIVE.format(card["repository"].removeprefix("https://github.com/"), card["commit"])
    with urllib.request.urlopen(url, timeout=30) as answer:
        content = answer.read(MAX_DOWNLOAD + 1)
    need(len(content) <= MAX_DOWNLOAD, "the archive is over 5 MB")
    return content


def unpack(archive, folder):
    """The files of ``folder``, by path, in memory: plain files only, as Recolle requires."""
    with gzip.GzipFile(fileobj=io.BytesIO(archive)) as packed:
        content = packed.read(MAX_CONTENTS + 1)
    need(len(content) <= MAX_CONTENTS, "the repository is over 20 MB")
    files = {}
    with tarfile.open(fileobj=io.BytesIO(content), mode="r:") as tar:
        for count, member in enumerate(tar):
            need(count < MAX_FILES, f"the repository holds over {MAX_FILES} files")
            path = PurePosixPath(member.name)
            need(not path.is_absolute() and ".." not in path.parts, "a file leaves its folder")
            inside = PurePosixPath(*path.parts[1:])
            if member.isdir() or folder and not inside.is_relative_to(folder):
                continue
            need(member.isreg() and not member.issparse(), f"{inside} is not a plain file")
            files[str(inside.relative_to(folder))] = tar.extractfile(member).read()
    return files


def fingerprint(files):
    lines = (f"{hashlib.sha256(files[n]).hexdigest()}  {n}\n" for n in sorted(files, key=str.encode))
    return hashlib.sha256("".join(lines).encode()).hexdigest()


def told(files, card):
    """What the page "Discover" shows, from the manifest."""
    need("plugin.py" in files and "manifest.yaml" in files, "manifest.yaml or plugin.py is missing")
    need(len(files["manifest.yaml"]) <= MAX_MANIFEST, "the manifest is too large")
    manifest = yaml.safe_load(files["manifest.yaml"])
    need(isinstance(manifest, dict), "the manifest is not readable")
    for name in ("id", "version"):
        need(manifest.get(name) == card[name], f"the manifest has another {name}")
    try:
        network = manifest["permissions"]["network"]
        shown = {
            "name": {language: manifest["name"][language] for language in ("en", "fr")},
            "description": {language: manifest["description"][language] for language in ("en", "fr")},
            "mode": manifest["mode"],
            "inputs": manifest["inputs"],
            "hosts": network["hosts"],
            "target": network["target"],
            "dns": network["dns"],
            "api_keys": [key["name"] for key in manifest["api_keys"]],
        }
    except (KeyError, TypeError) as missing:
        raise Refused(f"the manifest lacks {missing}") from None
    texts = [*shown["name"].values(), *shown["description"].values()]
    for name in ("inputs", "hosts", "api_keys"):
        need(isinstance(shown[name], list) and len(shown[name]) <= 100, f"{name} is not valid")
        texts += shown[name]
    need(all(isinstance(text, str) and 0 < len(text) <= 2000 for text in texts), "a text is not valid")
    need(shown["mode"] in ("passive", "active"), "mode is not valid")
    need(all(isinstance(shown[name], bool) for name in ("target", "dns")), "the network is not valid")
    need(not shown["target"] or shown["mode"] == "active", "it contacts the target: it is active")
    return shown


def build(root, get=download):
    """(the catalog, what is wrong with each refused card)."""
    plugins, problems = [], []
    for file in sorted((root / "cards").iterdir()):
        try:
            need(file.suffix == ".json", "only .json files here")
            card = read_card(file)
            files = unpack(get(card), card.get("path", ""))
            need(bool(files), "the folder is empty or missing at this commit")
            found = fingerprint(files)
            need(found == card["sha256"], f"the files have another fingerprint: {found}")
            plugins.append(card | told(files, card))
        except (Refused, OSError, EOFError, ValueError, tarfile.TarError, yaml.YAMLError) as problem:
            problems.append(f"cards/{file.name}: {problem}")
    revoked = json.loads((root / "revoked.json").read_text())
    return {"catalog_version": 1, "plugins": plugins, "revoked": revoked}, problems


def main():
    if sys.argv[1:] not in (["check"], ["build"]):
        sys.exit(__doc__)
    catalog, problems = build(ROOT)
    if problems:
        sys.exit("\n".join(ascii(problem)[1:-1] for problem in problems))
    if sys.argv[1] == "build":
        text = json.dumps(catalog, indent=2, ensure_ascii=False) + "\n"
        (ROOT / "index.json").write_text(text)
    print(f"{len(catalog['plugins'])} module(s), no problem")


if __name__ == "__main__":
    main()
