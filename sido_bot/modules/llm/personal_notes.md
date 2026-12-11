# Notes — module `llm/`

La fonction principale est `complete_prompt`. Elle reçoit l'objet `Settings` (provider et modèle lus dans le `.env`), le texte `user_prompt` (une chaîne) et, en option, `system_prompt` (une chaîne). Elle renvoie une chaîne : le texte brut de la réponse du modèle, sans fichier ni structure imposée.

Rien n'est stocké. La réponse reste en mémoire chez l'appelant. Le reste du fichier prépare seulement cet appel (choix du modèle, envoi à LiteLLM).

Le bloc `__main__` ne tourne qu'à la main : il appelle la fonction `complete_prompt` avec une phrase de test et affiche la chaîne reçue.
