# Propose a module

English | [Français](propose-a-module.fr.md)

> Proposals are not open yet. This page says what will be asked, so that you can prepare.

Your code stays in your own public GitHub repository. The catalog only holds a **card**: where the code is, which exact
version was reviewed, and the fingerprint of its files.

## The rules

A module is listed when it:

- [ ] has an open licence, written in your repository;
- [ ] declares every site it talks to, and is `active` as soon as it sends anything to the target;
- [ ] asks for the fewest permissions and keys it can work with;
- [ ] never bypasses a sign-in, a CAPTCHA or a limit of the service;
- [ ] never contacts the person looked for, nor triggers a message to them (a password reset, for example);
- [ ] holds no key and no data about a real person;
- [ ] has readable code: nothing hidden, compressed or downloaded while it runs;
- [ ] passes `tools.plugin validate`, and has a `health_check` on a public value when one exists;
- [ ] does not take the name of an official module, nor of a module already listed.

With API keys, add a `README.md` that says how to get each one, with the fewest rights, and how to revoke it.

## The card

One file, `cards/<id>.json`. What the module says of itself (name, sites, keys) is read in its manifest: never write it
in the card.

```json
{
  "id": "hsts_preload",
  "version": "0.1.0",
  "author": "Ada Example",
  "licence": "MIT",
  "repository": "https://github.com/ada-example/recolle-hsts",
  "commit": "0123456789abcdef0123456789abcdef01234567",
  "path": "hsts_preload",
  "sha256": "0123456789abcdef0123456789abcdef0123456789abcdef0123456789abcdef"
}
```

| Field | What to write |
|---|---|
| `id`, `version` | The same as in `manifest.yaml` |
| `author` | The name shown before installing, 100 characters at most |
| `licence` | Its [SPDX identifier](https://spdx.org/licenses/): `MIT`, `Apache-2.0`, `GPL-3.0-only`… |
| `repository` | `https://github.com/owner/name`, public, without a final slash |
| `commit` | The full commit, 40 characters. Never a branch nor a tag: they can move |
| `path` | The folder of the module in the repository. Leave it out when it is at the root |
| `sha256` | The fingerprint of its files (below) |

`git rev-parse HEAD` gives the commit. For the fingerprint, in the folder of the module of a fresh clone, so that no
extra file counts (on Linux):

```bash
find . -type f | sed 's|^\./||' | LC_ALL=C sort | xargs -d '\n' sha256sum | sha256sum
```

The module at the root of the repository? Run it on `git archive` instead, since `.git` must not count:

```bash
mkdir ../check && git archive HEAD | tar x -C ../check && cd ../check
```

To check it, in a clone of this repository (needs Python and PyYAML; the code of the module is read, never run):

```bash
python3 tools/catalog.py check
```

Leave `index.json` alone: it is made from the cards once a proposal is accepted (`python3 tools/catalog.py build`).

Limits: plain files only, no link; 1,000 files and 20 MB for the whole repository, 5 MB once compressed.

## Update a module

Each version needs a new card: new `version`, `commit` and `sha256`. Users get it when they run `make plugin-add`
again; nothing updates by itself. If the repository moves to another owner, the keys they had typed for the module are
erased.

## Withdrawal

A module is withdrawn when it harms its users, sends data it did not announce, or breaks the rules above. Either some
versions or all of them are, and the reason is shown to everyone who has it. You can ask for it yourself if you find a
flaw: see [SECURITY.md](../SECURITY.md).
