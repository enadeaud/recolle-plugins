# Les modules de la communauté de Recolle

[English](README.md) | Français

[Recolle](https://github.com/enadeaud/recolle) est un outil d'enquête OSINT local, fait de modules. Il est livré avec les siens, dits *officiels*. Ce
dépôt est le catalogue des autres : des modules écrits par la communauté, chacun dans son propre dépôt, et relus
avant d'être ajoutés.

> **Pas encore ouvert.** Le catalogue ne contient qu'un module de test, `hsts_preload`, et n'accepte pas encore de proposition : il ouvrira avec la version
> publique de Recolle, prévue en février 2027. D'ici là, `make plugin-add` répond que le catalogue ne peut pas être
> lu. Vous pouvez déjà [écrire un module](docs/write-a-module.fr.md) et l'utiliser sur votre machine.

## Installer un module

Il faut Recolle 2.14.0 ou plus récent, démarré au moins une fois. Dans son dossier :

```bash
make plugin-add ID=un_module
```

Le terminal montre qui a écrit le module, sa licence, à qui il parle et les clés qu'il demande. Rien n'est installé
avant que vous répondiez `y`. Ouvrez ensuite la page *Plugins* et cliquez sur *Recharger les plugins*.

| Commande | Ce qu'elle fait |
|---|---|
| `make plugin-add ID=un_module` | Installe le module, ou prend sa nouvelle version |
| `make plugin-list` | Liste les modules de la communauté que vous avez |
| `make plugin-remove ID=un_module` | Le désinstalle, avec ses clés API. Ses résultats restent |

## Avant de répondre oui

- **Lisez à qui il parle.** Recolle bloque toute adresse non déclarée, mais un module peut envoyer ce que vous
  cherchez à celles qu'il a déclarées.
- **Il ne se lance jamais seul.** Vous le choisissez par son nom à chaque fois. Il porte la mention *Communauté*.
- **Une relecture n'est pas une garantie.** Elle porte sur une version précise, et seule cette version est installée.
- **Vos fichiers.** Sous Linux 5.13 ou plus récent, un module ne peut pas les lire. Ailleurs, une seconde question
  vous prévient : répondez non si vous n'avez pas confiance en l'auteur.

## Si un module se révèle dangereux

Il est retiré du catalogue, avec la raison. Recolle refuse de l'installer et l'éteint là où il est installé : il lit la
liste une fois par semaine, seulement si vous avez au moins un module de la communauté. Rien n'est effacé.

Pour en signaler un, voir [SECURITY.md](SECURITY.md) (en anglais).

## En écrire un

- [Écrire un module](docs/write-a-module.fr.md) : un exemple complet, du dossier vide au premier résultat.
- [Proposer un module](docs/propose-a-module.fr.md) : les règles, la fiche, les mises à jour et le retrait.
- [Référence complète](https://github.com/enadeaud/recolle/blob/main/docs/plugins.md) (en anglais) : chaque champ et chaque fonction.

## Licence

Chaque module a sa propre licence, choisie par son auteur et affichée avant l'installation. Celle de ce dépôt n'est
pas encore choisie.
