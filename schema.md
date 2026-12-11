# Schéma du workflow

La crontab de l'utilisateur lance `python -m sido_bot.jobs.audit` (mercredi 06:00). Le job vérifie l'API GitHub, PostgreSQL, puis un appel LLM factice. S'il y a un échec, il s'arrête. Sinon il traite chaque membre de `config/members.yaml`. Un dépôt déjà présent dans `scanned_repos` est ignoré sans télécharger son README. Pour les autres, un seul mail part par membre, avec une pièce jointe par proposition, puis ces dépôts sont marqués. Le texte du README n'est pas conservé.

Si `LIST_REPOS_ONLY` est vrai, le job liste les dépôts et s'arrête avant PostgreSQL et le LLM.

```mermaid
flowchart TD
    cron[crontab : mercredi 06:00] --> job[jobs/audit]
    job --> gh{API GitHub ok ?}
    gh -->|non| stopGh[arrêt]
    gh -->|oui| pg{PostgreSQL ok ?}
    pg -->|non| stopPg[arrêt]
    pg -->|oui| ping{LLM : un appel factice ok ?}
    ping -->|non| stopLlm[arrêt]
    ping -->|oui| users[chaque membre de members.yaml, l'un après l'autre]
    users --> list[chaque dépôt de ce membre, l'un après l'autre]
    list --> seen{déjà dans scanned_repos ?}
    seen -->|oui| skip[README non téléchargé]
    seen -->|non| readmes[github : README]
    readmes --> status[analysis : absent, vide, ou non vide]
    status --> files[github : RepoFiles]
    files --> branch{statut}
    branch -->|absent ou vide| create[create_readme]
    branch -->|non vide| review[evaluate_readme : 500 premiers mots]
    review --> ok{le début décrit le projet ?}
    ok -->|oui| markok[scanned_repos : ok]
    ok -->|non| rewrite[create_readme]
    create --> pile[proposition gardée pour le mail]
    rewrite --> pile
    skip --> finMembre[après le dernier dépôt du membre]
    markok --> finMembre
    pile --> finMembre
    finMembre --> mail{au moins une proposition ?}
    mail -->|non| rien[rien à envoyer, membre suivant]
    mail -->|oui| send[un mail, markdown en pièce jointe .txt]
    send --> mark[scanned_repos : ces dépôts, membre suivant]
```

## Ce qui circule

| Étape | Objet en mémoire | Ensuite |
|---|---|---|
| Liste | `Repo` | sert à chercher le README et les fichiers |
| README GitHub | `RepoReadme` puis `RepoAnalysis` | le statut choisit la branche |
| Fichiers utiles | `RepoFiles` | jeté dès que le markdown est prêt |
| Proposition | `ReadmeResult.proposed_readme` (chaîne markdown) | pièce jointe `.txt` du mail, puis jetée |
| Déjà vu | une ligne de `scanned_repos` (dépôt, membre, statut, issue) | le texte du README n'y est pas |

L'email vient de la ligne du membre dans `config/members.yaml`, pas de `ReadmeResult`.
