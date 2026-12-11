# Notes — dossier `readme_evaluation_creation/`

Ce dossier décide quoi faire d'un README déjà classé par le dossier `analysis/`. Il ne va pas chercher les dépôts lui-même et n'écrit rien sur disque : le résultat reste en mémoire pour celui qui l'appelle (plus tard le job, aujourd'hui un essai manuel).

Deux cas, selon le statut du README :

- absent ou vide : la fonction `create_readme` rédige un README à partir de l'objet `RepoFiles` et le renvoie dans l'objet `ReadmeResult` ;
- déjà rempli : la fonction `evaluate_readme` compare l'ouverture du README à l'objet `RepoFiles` et renvoie oui ou non dans le même objet.

Le fichier `tester.py` sert seulement à essayer ce parcours à la main, après la liste GitHub et le classement.

############################################################

`my_models.py` — l'objet `ReadmeResult` : un markdown (`proposed_readme`) ou un booléen (`opening_describes_project_well`).

`prompts.py` — textes en dur. `generation_user_prompt` reçoit l'objet `RepoAnalysis` et l'objet `RepoFiles`, et renvoie une chaîne. `review_user_prompt` reçoit le nom du dépôt, l'ouverture et l'objet `RepoFiles`, et renvoie une chaîne.

`create.py` — la fonction `create_readme` reçoit l'objet `Settings`, l'objet `RepoAnalysis` et l'objet `RepoFiles`. Elle renvoie l'objet `ReadmeResult` avec le markdown.

`evaluate.py` — la fonction `evaluate_readme` reçoit les mêmes objets. Elle renvoie l'objet `ReadmeResult` avec le booléen.

`tester.py` — la fonction `main` ne reçoit rien et n'affiche que le nom, le statut, puis le début du README ou « bien / mal décrit ».
