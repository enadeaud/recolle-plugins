# Proposer un module

[English](propose-a-module.md) | Français

> Les propositions ne sont pas encore ouvertes. Cette page dit ce qui sera demandé, pour vous préparer.

Votre code reste dans votre propre dépôt GitHub public. Le catalogue ne garde qu'une **fiche** : où est le code, quelle
version exacte a été relue, et l'empreinte de ses fichiers.

## Les règles

Un module est ajouté s'il :

- [ ] a une licence libre, écrite dans votre dépôt ;
- [ ] déclare chaque site auquel il parle, et est `active` dès qu'il envoie quelque chose à la cible ;
- [ ] demande le moins de permissions et de clés possible ;
- [ ] ne contourne jamais une connexion, un CAPTCHA ou une limite du service ;
- [ ] ne contacte jamais la personne cherchée, et ne lui fait envoyer aucun message (mot de passe oublié, par exemple) ;
- [ ] ne contient aucune clé ni donnée sur une vraie personne ;
- [ ] a un code lisible : rien de caché, de compressé ou de téléchargé pendant qu'il tourne ;
- [ ] passe `tools.plugin validate`, et a un `health_check` sur une valeur publique quand il en existe une ;
- [ ] ne prend pas le nom d'un module officiel, ni d'un module déjà dans le catalogue.

S'il demande des clés API, ajoutez un `README.md` qui dit comment obtenir chacune, avec le moins de droits possible, et
comment la révoquer.

## La fiche

Un seul fichier, `cards/<id>.json`. Ce que le module dit de lui-même (nom, sites, clés) est lu dans son manifeste : ne
l'écrivez jamais dans la fiche.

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

| Champ | Ce qu'il faut écrire |
|---|---|
| `id`, `version` | Les mêmes que dans `manifest.yaml` |
| `author` | Le nom affiché avant l'installation, 100 caractères au plus |
| `licence` | Son [identifiant SPDX](https://spdx.org/licenses/) : `MIT`, `Apache-2.0`, `GPL-3.0-only`… |
| `repository` | `https://github.com/proprietaire/nom`, public, sans barre à la fin |
| `commit` | Le commit complet, 40 caractères. Jamais une branche ni une étiquette : elles peuvent bouger |
| `path` | Le dossier du module dans le dépôt. À ne pas mettre s'il est à la racine |
| `sha256` | L'empreinte de ses fichiers (ci-dessous) |

`git rev-parse HEAD` donne le commit. Pour l'empreinte, dans le dossier du module d'un clone tout neuf, pour qu'aucun
fichier en trop ne compte (sous Linux) :

```bash
find . -type f | sed 's|^\./||' | LC_ALL=C sort | xargs -d '\n' sha256sum | sha256sum
```

Le module est à la racine du dépôt ? Passez d'abord par `git archive`, car `.git` ne doit pas compter :

```bash
mkdir ../check && git archive HEAD | tar x -C ../check && cd ../check
```

Pour la contrôler, dans un clone de ce dépôt (il faut Python et PyYAML ; le code du module est lu, jamais exécuté) :

```bash
python3 tools/catalog.py check
```

Ne touchez pas à `index.json` : il est fabriqué à partir des fiches une fois la proposition acceptée
(`python3 tools/catalog.py build`).

Limites : des fichiers simples, aucun lien ; 1 000 fichiers et 20 Mo pour tout le dépôt, 5 Mo une fois compressé.

## Mettre à jour un module

Chaque version demande une nouvelle fiche : nouveaux `version`, `commit` et `sha256`. Les utilisateurs la prennent en
relançant `make plugin-add` ; rien ne se met à jour tout seul. Si le dépôt change de propriétaire, les clés qu'ils
avaient tapées pour ce module sont effacées.

## Retrait

Un module est retiré s'il nuit à ses utilisateurs, envoie des données sans l'avoir annoncé ou ne respecte plus les
règles ci-dessus. Certaines versions ou toutes le sont, et la raison est montrée à tous ceux qui l'ont. Vous pouvez le
demander vous-même si vous trouvez une faille : voir [SECURITY.md](../SECURITY.md) (en anglais).
