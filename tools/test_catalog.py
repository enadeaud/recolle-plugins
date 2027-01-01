"""python3 -m unittest discover tools    (no network)"""

import io
import json
import tarfile
import tempfile
import unittest
from pathlib import Path

import catalog

MANIFEST = """
id: some_module
version: 1.0.0
name: { en: Some, fr: Un }
description: { en: Does it., fr: Le fait. }
mode: passive
inputs: [domain]
permissions: { network: { dns: false, target: false, hosts: [a.example] }, filesystem: none }
api_keys: []
"""


def archive(files, link=None):
    out = io.BytesIO()
    with tarfile.open(fileobj=out, mode="w:gz") as tar:
        for name, text in files.items():
            member = tarfile.TarInfo(f"repo-1/{name}")
            member.size = len(text.encode())
            tar.addfile(member, io.BytesIO(text.encode()))
        if link:
            member = tarfile.TarInfo(f"repo-1/{link}")
            member.type, member.linkname = tarfile.SYMTYPE, "/etc/passwd"
            tar.addfile(member)
    return out.getvalue()


class Cards(unittest.TestCase):
    def built(self, packed=None, manifest=MANIFEST, name="some_module.json", revoked="[]", **changed):
        files = {"manifest.yaml": manifest, "plugin.py": "raise SystemExit('never run')"}
        packed = packed or archive({f"m/{n}": text for n, text in files.items()})
        card = {
            "id": "some_module",
            "version": "1.0.0",
            "author": "Ada",
            "licence": "MIT",
            "repository": "https://github.com/ada/some",
            "commit": "a" * 40,
            "path": "m",
            "sha256": catalog.fingerprint({n: text.encode() for n, text in files.items()}),
        } | changed
        with tempfile.TemporaryDirectory() as folder:
            root = Path(folder)
            (root / "cards").mkdir()
            (root / "cards" / name).write_text(json.dumps(card))
            (root / "revoked.json").write_text(revoked)
            return catalog.build(root, lambda _: packed)

    def refused(self, why, **how):
        built, problems = self.built(**how)
        self.assertEqual(built["plugins"], [])
        self.assertIn(why, problems[0])

    def test_a_right_card_says_what_its_manifest_says(self):
        built, problems = self.built()
        self.assertEqual(problems, [])
        self.assertEqual(built["plugins"][0]["hosts"], ["a.example"])
        self.assertEqual(built["plugins"][0]["name"]["fr"], "Un")

    def test_what_is_refused(self):
        self.refused("another fingerprint", sha256="0" * 64)
        self.refused("another version", version="2.0.0")
        self.refused("version is not valid", version="01.0.0")
        self.refused("author is not valid", author="a\u202eb")
        self.refused("commit is not valid", commit="main")
        self.refused("path is not valid", path="../m")
        self.refused("repository is not valid", repository="https://evil.example/a/b")
        self.refused("licence must be chosen", licence="NOASSERTION")
        self.refused("the fields are", reviewed="yes")
        self.refused("named after the id", name="other.json")
        self.refused("empty or missing", path="elsewhere")

    def test_a_withdrawal_that_would_not_be_read_is_refused(self):
        reason = {"en": "Sends it all.", "fr": "Envoie tout."}
        good = {"id": "bad_module", "reason": reason, "commits": ["b" * 40]}
        self.assertEqual(self.built(revoked=json.dumps([good]))[1], [])
        for bad in ({"reason": {"en": "x"}}, {"commits": ["b" * 7]}, {"commits": []}, {"id": "Bad"}):
            problems = self.built(revoked=json.dumps([good | bad]))[1]
            self.assertIn("revoked.json", problems[0])

    def test_an_archive_that_holds_more_than_files_is_refused(self):
        self.refused("not a plain file", packed=archive({"m/plugin.py": ""}, link="m/key"))
        self.refused("leaves its folder", packed=archive({"../../x": ""}))
        self.refused("leaves its folder", packed=archive({"m/a\\b": ""}))
        self.refused("cards/", packed=b"\x1f\x8b\x08\0\0\0\0\0\0\0not gzip")

    def test_a_manifest_that_lies_or_is_hostile_is_refused(self):
        def changed(old, new):
            manifest = MANIFEST.replace(old, new)
            files = {"m/manifest.yaml": manifest, "m/plugin.py": ""}
            content = {n[2:]: text.encode() for n, text in files.items()}
            return {"packed": archive(files), "sha256": catalog.fingerprint(content)}

        self.refused("it is active", **changed("target: false", "target: true"))
        self.refused("lacks", **changed("api_keys: []", ""))
        self.refused("hosts is not valid", **changed("[a.example]", "[{a: b}]"))
        for old, new in (
            ("[domain]", "[Domain]"),
            ("Does it.", "x" * 1001),
            ("Does it.", '"\\e[31mred"'),
            ("Does it.", '"\\u202Eabc"'),
            ("Does it.", '"\\uD800"'),
            ("[a.example]", f"[{'a' * 254}]"),
            ("api_keys: []", "api_keys: [" + "{ name: k }, " * 21 + "]"),
            ("mode: passive", "mode: " + "[" * 5000),
        ):
            with self.subTest(new=new[:20]):
                self.refused("cards/", **changed(old, new))
        self.refused("cards/", **changed("mode: passive", "mode: !!python/object/apply:os.getcwd []"))


if __name__ == "__main__":
    unittest.main()
