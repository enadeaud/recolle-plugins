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
import zlib
from pathlib import Path, PurePosixPath

import yaml

ROOT = Path(__file__).resolve().parent.parent
ARCHIVE = "https://codeload.github.com/{}/tar.gz/{}"
# The limits of Recolle (core/catalog.py): past them it refuses to install.
MAX_DOWNLOAD, MAX_CONTENTS, MAX_FILES = 5 << 20, 20 << 20, 1000
MAX_MANIFEST = 200_000
# Recolle refuses a whole catalog for one wrong value: these are the limits of its contract
# (docs/contracts/v1/plugin-catalog.schema.json), never looser.
MAX_TEXT = 1000
LISTS = {"inputs": (100, r"[a-z][a-z0-9_]{0,63}"), "hosts": (100, r"[a-z0-9.*-]{1,253}"), "api_keys": (20, r"[a-z][a-z0-9_]{0,63}")}
ID = r"[a-z][a-z0-9_-]{0,63}"
COMMIT = r"[0-9a-f]{40}"
NUMBER = r"(?:0|[1-9][0-9]{0,8})"
PART = r"(?!\.{1,2}(?:/|$))[A-Za-z0-9._-]+"
CARD = {
    "id": ID,
    "version": rf"{NUMBER}\.{NUMBER}\.{NUMBER}",
    "author": r".{1,100}",
    "licence": r"[A-Za-z0-9][A-Za-z0-9.+ ()-]{0,99}",
    "repository": r"https://github\.com/[A-Za-z0-9][A-Za-z0-9-]{0,38}/(?!\.{1,2}$)[A-Za-z0-9._-]{1,100}",
    "commit": COMMIT,
    "sha256": r"[0-9a-f]{64}",
    "path": rf"(?=.{{1,200}}$){PART}(?:/{PART})*",
}


class Refused(Exception):
    """Why a card is not accepted."""


WRONG = (Refused, OSError, EOFError, ValueError, RecursionError, zlib.error, tarfile.TarError, yaml.YAMLError)


def need(condition, why):
    if not condition:
        raise Refused(why)


def plain(text, longest=MAX_TEXT):
    """One line of visible characters: no escape sequence, direction mark nor broken Unicode."""
    spaces = text.translate({0xA0: " ", 0x202F: " "}) if isinstance(text, str) else ""  # French
    return 0 < len(spaces) <= longest and spaces.isprintable()


def read_card(file):
    need(not file.is_symlink(), "a card is a plain file")
    card = json.loads(file.read_text())
    need(isinstance(card, dict), "a card is an object")
    need(set(card) | {"path"} == set(CARD), f"the fields are {', '.join(CARD)} (path is optional)")
    for name, value in card.items():
        need(isinstance(value, str) and re.fullmatch(CARD[name], value), f"{name} is not valid")
    need(plain(card["author"]), "author is not valid")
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
            leaves = path.is_absolute() or ".." in path.parts or {"\\", "\0"} & {*member.name}
            need(not leaves, "a file leaves its folder")
            inside = PurePosixPath(*path.parts[1:])
            if member.isdir() or folder and not inside.is_relative_to(folder):
                continue
            need(member.isreg() and not member.issparse(), f"{inside} is not a plain file")
            name = str(inside.relative_to(folder))
            need(name != "." and name not in files, f"{name} is there twice")
            files[name] = tar.extractfile(member).read()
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
    for name in ("name", "description"):
        need(all(map(plain, shown[name].values())), f"{name}: one line, {MAX_TEXT} characters at most")
    for name, (most, pattern) in LISTS.items():
        values = shown[name]
        need(isinstance(values, list) and len(values) <= most, f"{name} is not valid")
        right = all(isinstance(v, str) and re.fullmatch(pattern, v) for v in values)
        need(right, f"{name} is not valid")
    need(shown["mode"] in ("passive", "active"), "mode is not valid")
    need(all(isinstance(shown[name], bool) for name in ("target", "dns")), "the network is not valid")
    need(not shown["target"] or shown["mode"] == "active", "it contacts the target: it is active")
    return shown


def withdrawn(root):
    """revoked.json: a wrong one would stop every tool from reading the withdrawals."""
    revoked = json.loads((root / "revoked.json").read_text())
    need(isinstance(revoked, list), "a list")
    for one in revoked:
        need(isinstance(one, dict) and {"id", "reason"} <= set(one) <= {"id", "reason", "commits"}, "id, reason, commits")
        need(isinstance(one["id"], str) and re.fullmatch(ID, one["id"]), "id is not valid")
        reason = one["reason"]
        need(isinstance(reason, dict) and set(reason) == {"en", "fr"}, "the reason is in en and fr")
        need(all(map(plain, reason.values())), "the reason is not valid")
        commits = one.get("commits", ["a" * 40])
        need(isinstance(commits, list) and 0 < len(commits) <= 1000, "commits is not valid")
        right = all(isinstance(c, str) and re.fullmatch(COMMIT, c) for c in commits)
        need(right, "a commit is its 40 characters")
    return revoked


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
        except WRONG as problem:
            problems.append(f"cards/{file.name}: {problem}")
    revoked = []
    try:
        revoked = withdrawn(root)
    except WRONG as problem:
        problems.append(f"revoked.json: {problem}")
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
