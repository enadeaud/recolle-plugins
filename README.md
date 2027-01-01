# Recolle community modules

English | [Français](README.fr.md)

[Recolle](https://github.com/enadeaud/recolle) is a local OSINT investigation tool built from modules. It comes with its own, called *official*. This
repository is the catalog of the others: modules written by the community, in their own repositories, and reviewed
before they are listed.

> **Opening soon.** Recolle itself is not public yet: its main repository will be available in late January or early
> February 2027, and the links to it do not work until then. This catalog only holds one test module, `hsts_preload`,
> and takes no proposal before that date. You can already read how to [write a module](docs/write-a-module.md).

## Install a module

You need Recolle 2.14.0 or later, started at least once. In its folder:

```bash
make plugin-add ID=some_module
```

The terminal shows who wrote the module, its licence, whom it talks to and the keys it asks for. Nothing is
installed before you answer `y`. Then open the *Plugins* page and press *Reload plugins*.

| Command | What it does |
|---|---|
| `make plugin-add ID=some_module` | Installs the module, or takes its newer version |
| `make plugin-list` | Lists the community modules you have |
| `make plugin-remove ID=some_module` | Removes it, with its API keys. Its results stay |

## Before you answer yes

- **Read whom it talks to.** Recolle blocks any address that is not declared, but a module can send what you search
  to those that are.
- **It never runs by itself.** You choose it by name each time. It carries the *Community* badge.
- **A review is not a guarantee.** It looks at one exact version, and only that version is installed.
- **Your files.** On Linux 5.13 or later a module cannot read them. Elsewhere a second question warns you: answer no
  unless you trust the author.

## When a module turns out to be harmful

It is withdrawn from the catalog, with the reason. Recolle refuses to install it, and turns it off where it is
installed: it reads the list once a week, only if you have at least one community module. Nothing is deleted.

To report one, see [SECURITY.md](SECURITY.md).

## Write one

- [Write a module](docs/write-a-module.md): a complete example, from an empty folder to its first result.
- [Propose a module](docs/propose-a-module.md): the rules, the card, updates and withdrawal.
- [Full reference](https://github.com/enadeaud/recolle/blob/main/docs/plugins.md): every field and every function.

## Licence

Each module has its own licence, chosen by its author and shown before it is installed. The licence of this
repository has not been chosen yet.
