après avoir crée un serveur podman + cree dans postgres.env les variables (POSTGRES_USER, POSTGRES_PASSWORD, POSTGRES_DB), lance la commande pour creer le conteneur : 


podman run -d   --name sido-bot-pg-container   --env-file postgres.env   -p 127.0.0.1:5434:5432   -v sido_pgdata:/var/lib/postgresql/data   docker.io/library/postgres:17


Commandes postgres :

conn=psycopg.connect( noms, mdp de la base)  #psycopg =wrapper postgres pour python
puis conn.execute( REQUETES : SELECT, INSERT INTO, CREATE TABLE, DELETE FROM, UPDATE)

exemple : ""SELECT repo_full_name FROM scanned_repos WHERE repo_full_name = %s",
            (repo_full_name,),"