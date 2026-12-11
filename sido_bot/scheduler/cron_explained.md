dans la crontab il suffit d ajouter :

0 6 * * 3 cd /home/pbedu/sido_github_scanning_bot && .venv/bin/python -m sido_bot.jobs.audit >> /home/pbedu/sido_github_scanning_bot/data/audit.log 2>&1