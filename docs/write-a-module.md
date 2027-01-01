# Write a module

English | [Français](write-a-module.fr.md)

A module is a folder with two files: `manifest.yaml` says what it does and what it may reach, `plugin.py` does it. You
write no interface: Recolle draws the results from their types.

This page builds a real one. `hsts_preload` asks [hstspreload.org](https://hstspreload.org) whether a domain is in the
list of sites that browsers only open in HTTPS. No key is needed.

## 1. Prepare the folder

You need Recolle [installed without Docker](https://github.com/enadeaud/recolle/blob/main/docs/install.md#by-hand-without-a-container), to run its
checks. In its folder:

```bash
mkdir plugins/hsts_preload
```

The name of the folder is the `id` of the module.

## 2. Say what it does

`plugins/hsts_preload/manifest.yaml`:

```yaml
id: hsts_preload
name: { en: HTTPS-only list, fr: Liste HTTPS obligatoire }
version: 0.1.0
api_version: 1
description:
  en: Says whether browsers only ever open this domain in HTTPS.
  fr: Dit si les navigateurs n'ouvrent ce domaine qu'en HTTPS.
mode: passive
data_origins: [hsts_preload/browser_list]
themes: [domains]
inputs: [domain]
outputs:
  entity_types: [domain, hsts_status]
  relation_types: [has_hsts_status]
dependencies: []
permissions:
  network: { dns: false, target: false, hosts: [hstspreload.org] }
  filesystem: none
api_keys: []
health_check: { type: domain, key: github.com }
types:
  entity_types:
    - type: hsts_status
      label: { en: HTTPS-only status, fr: Statut HTTPS obligatoire }
      icon: lock-closed
      attributes:
        status: { kind: string, label: { en: Status, fr: Statut } }
  relation_types:
    - type: has_hsts_status
      label: { en: Has the HTTPS-only status, fr: A le statut HTTPS obligatoire }
      description:
        en: What the list of the browsers says of a domain.
        fr: Ce que la liste des navigateurs dit d'un domaine.
      source_types: [domain]
      target_types: [hsts_status]
      cardinality: one_to_one
      attributes: {}
```

What matters most:

- **`mode: passive`**: nothing is sent to the domain itself. As soon as one request goes to the target, it is
  `active`, and the user has to accept it.
- **`hosts`**: the only addresses it can reach. Anything else is refused.
- **`outputs`**: the types it gives. `domain` already exists in Recolle; `hsts_status` is new, so it is declared under
  `types`. Use an existing type whenever one fits.
- **`health_check`**: a public, harmless value that always gives a result. Never a private person.

## 3. Do it

`plugins/hsts_preload/plugin.py`:

```python
"""Whether a domain is in the HTTPS-only list of the browsers. One request."""

import base64
import json
from urllib.parse import quote

HOST = "hstspreload.org"
KNOWN = {"preloaded", "pending", "rejected", "unknown"}


async def run(ctx):
    domain = ctx.input["key"]
    address = f"https://{HOST}/api/v2/status?domain={quote(domain)}"
    response, evidence = await ctx.http("GET", address, [["Accept", "application/json"]])
    if response["status"] != 200:
        raise ctx.failure("upstream_error", True, host=HOST, status=response["status"])
    try:
        answer = json.loads(base64.b64decode(response["body_base64"]))
        status = answer["status"]
    except (ValueError, KeyError, TypeError):
        ctx.unreadable(HOST, response)
        return
    if status not in KNOWN:
        ctx.unreadable(HOST, response)
        return
    if status != "unknown":  # "unknown": the domain is not in the list, nothing to show
        ctx.entity("domain", domain, evidence=[evidence], confidence=ctx.input["confidence"])
        ctx.entity(
            "hsts_status",
            domain,
            evidence=[evidence],
            attributes={"status": status},
            confidence=0.95,
        )
        ctx.relation(
            "has_hsts_status",
            ("domain", domain),
            ("hsts_status", domain),
            evidence=[evidence],
            confidence=0.95,
        )
    ctx.progress(1, 1)
```

Three habits to keep:

- **Each result cites its evidence**, the raw answer it comes from, and says how sure it is, from 0 to 1.
- **An answer you cannot read is not "nothing found".** Say it with `ctx.unreadable` or `ctx.failure`.
- **Distrust every answer.** Check its shape before using it.

## 4. Check it, then run it

```bash
uv run python -m tools.plugin validate plugins/hsts_preload
```

It names the line of each problem. Then ask the real service:

```bash
uv run python -m tools.live_check --only hsts_preload
```

`OK` means it found something. To see it in the interface, open *Plugins*, press *Reload plugins*, and start an
investigation on `github.com` with it. In your own `plugins/` folder it shows as *Official*: the *Community* badge
comes with an installation from the catalog.

## Going further

- **More to copy**: `plugins/_template` (DNS) and `plugins/_example_type` (no network), in Recolle.
- **Keys, options, several requests, tables and graph**: the [full reference](https://github.com/enadeaud/recolle/blob/main/docs/plugins.md).
- **No extra library**: a module has Python's standard library and what Recolle already installs.
- **Ready?** [Propose it](propose-a-module.md).
