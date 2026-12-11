# Notes — module `analysis/`

Ce module regarde le README déjà téléchargé et dit dans quel cas on est. Il n’appelle pas le LLM, ne contacte pas GitHub et n’écrit aucun fichier.

On lui donne un objet `RepoReadme` (nom du dépôt + texte du README, ou `None` s’il n’y en a pas). Il renvoie un objet `RepoAnalysis` avec trois champs : le nom du dépôt, le statut, et le texte du README (inchangé).

Les trois valeurs possibles de l’enum `ReadmeStatus` :

- `missing` — pas de README
- `present_but_empty` — un README existe, mais il est vide
- `present_not_empty` — un README avec du contenu

À partir du statut, l’appelant décide lui-même : `missing` ou `present_but_empty` mène à une génération, `present_not_empty` à une revue. L’enum n’a pas de méthode pour ça.

La fonction `analyze_repo` traite un seul dépôt. La fonction `analyze_repos` applique la même chose à toute la liste et renvoie la liste des résultats. La variable locale `by_status` sert uniquement à compter les statuts dans les logs, elle n’est pas conservée.

Rien n’est gardé dans le module après l’appel (à part le logger `log`). Les variables `with_readme` et `analyses` restent chez celui qui appelle. Le fichier `data/readme_snapshot.json` est écrit par le module `github/`, avant l’analyse : c’est le README brut, pas le classement.

Le bloc `__main__` sert à tester à la main : liste des dépôts, téléchargement des README, analyse, puis affichage dans le terminal.
