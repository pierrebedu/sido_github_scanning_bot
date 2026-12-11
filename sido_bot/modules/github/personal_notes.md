# Notes — module `github/`

Le fichier `client.py` liste les dépôts. La fonction `list_author_repos_from_settings` reçoit l'objet `Settings` et renvoie une liste d'objets `Repo` (`full_name`, `pushed_at`). Rien n'est stocké : la liste reste en mémoire chez l'appelant.

Le fichier `fetch_readme.py` ajoute le texte du README. La fonction `fetch_readmes_from_settings` reçoit l'objet `Settings` et une liste d'objets `Repo`, et renvoie une liste d'objets `RepoReadme` (`full_name`, `pushed_at`, `readme_content` : le texte, ou `None` s'il n'y a pas de README). La fonction `save_readme_snapshot` reçoit cette liste et l'écrit dans le fichier `data/readme_snapshot.json`. La fonction `load_readme_snapshot` relit ce fichier et renvoie à nouveau une liste d'objets `RepoReadme`.

Les blocs `__main__` ne tournent que si on lance le fichier à la main. Celui de `client.py` affiche la liste d'objets `Repo`. Celui de `fetch_readme.py` enchaîne la liste, les README, l'écriture du fichier `data/readme_snapshot.json`, puis affiche le résultat.
