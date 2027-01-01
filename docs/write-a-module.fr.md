# Écrire un module

[English](write-a-module.md) | Français

Un module est un dossier avec deux fichiers : `manifest.yaml` dit ce qu'il fait et ce qu'il peut joindre, `plugin.py`
le fait. Vous n'écrivez aucune interface : Recolle affiche les résultats d'après leurs types.

Cette page en construit un vrai. `hsts_preload` demande à [hstspreload.org](https://hstspreload.org) si un domaine est
dans la liste des sites que les navigateurs n'ouvrent qu'en HTTPS. Aucune clé n'est nécessaire.

## 1. Préparer le dossier

Il faut Recolle [installé sans Docker](https://github.com/enadeaud/recolle/blob/main/docs/install.md#by-hand-without-a-container), pour lancer ses
contrôles. Dans son dossier :

```bash
mkdir plugins/hsts_preload
```

Le nom du dossier est l'`id` du module.

## 2. Dire ce qu'il fait

`plugins/hsts_preload/manifest.yaml` :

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

Le plus important :

- **`mode: passive`** : rien n'est envoyé au domaine lui-même. Dès qu'une requête part vers la cible, le module est
  `active`, et l'utilisateur doit l'accepter.
- **`hosts`** : les seules adresses qu'il peut joindre. Toute autre est refusée.
- **`outputs`** : les types qu'il donne. `domain` existe déjà dans Recolle ; `hsts_status` est nouveau, il est donc
  déclaré dans `types`. Prenez un type existant dès qu'il convient.
- **`health_check`** : une valeur publique et sans risque, qui donne toujours un résultat. Jamais une personne privée.

## 3. Le faire

`plugins/hsts_preload/plugin.py` :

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

Trois habitudes à garder :

- **Chaque résultat cite sa preuve**, la réponse brute dont il vient, et dit à quel point il est sûr, de 0 à 1.
- **Une réponse illisible n'est pas « rien trouvé ».** Dites-le avec `ctx.unreadable` ou `ctx.failure`.
- **Méfiez-vous de chaque réponse.** Vérifiez sa forme avant de l'utiliser.

## 4. Le vérifier, puis le lancer

```bash
uv run python -m tools.plugin validate plugins/hsts_preload
```

La commande indique où est chaque problème. Demandez ensuite au vrai service :

```bash
uv run python -m tools.live_check --only hsts_preload
```

`OK` veut dire qu'il a trouvé quelque chose. Pour le voir dans l'interface, ouvrez *Plugins*, cliquez sur *Recharger
les plugins*, puis lancez une investigation sur `github.com` avec lui. Dans votre propre dossier `plugins/`, il
s'affiche comme *Officiel* : la mention *Communauté* vient avec une installation depuis le catalogue.

## Aller plus loin

- **D'autres exemples à copier** : `plugins/_template` (DNS) et `plugins/_example_type` (sans réseau), dans Recolle.
- **Clés, options, plusieurs requêtes, tableaux et graphe** : la
  [référence complète](https://github.com/enadeaud/recolle/blob/main/docs/plugins.md) (en anglais).
- **Pas de bibliothèque en plus** : un module dispose de la bibliothèque standard de Python et de ce que Recolle
  installe déjà.
- **Prêt ?** [Proposez-le](propose-a-module.fr.md).
