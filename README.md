# sido-bot

Ce bot scanne les dépôts GitHub de l'équipe et envoie un mail, avec une proposition, si un README manque ou si ses 500 premiers mots ne décrivent pas le projet.
Le job est `python -m sido_bot.jobs.audit`. La crontab de l'utilisateur le lance mercredi à 06:00. Cette crontab est hors du dépôt.

```
sido_bot/
│
├── config.py         Variables d'environnement (.env) validées via Pydantic
├── log_config.py     Journalisation structurée (structlog)
│
├── modules/          Code métier, découpé par responsabilité
│   ├── github/       Accès à l'API GitHub (liste de repos, contenu README)
│   ├── analysis/     Classification des README (absent / vide / non vide), sans LLM
│   ├── llm/          Appels LLM via LiteLLM
│   ├── readme_evaluation_creation/
│   │                 Évaluation ou génération de README avec le LLM
│   ├── notification/ Envoi d'emails (SMTP)
│   └── state/        Mémoire persistante des repos déjà traités (base postgres independante)
│
└── jobs/             Pipeline d'audit : enchaîne les modules

config/               Configuration statique (ex. correspondance login GitHub → email)

data/                 Fichiers produits en local lors des exécutions 

tests/
├── unit/             Tests unitaires par module (sans réseau)
└── integration/      Tests bout-en-bout (à venir)
```

### Règle de dépendance

```
jobs → modules
```

Les modules ne se connaissent pas entre eux. Seul `jobs/` les assemble. La crontab appelle ce job, elle ne fait pas partie du code.

TO DO :
- logging a été effacé (a refaire) et les tests non suivis.
