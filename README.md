# TriDossier

Application locale pour trier, indexer et retrouver tes fichiers (docs + photos) comme un moteur de recherche personnel.

## Ce que ca fait

1. Surveille tes dossiers (Documents, Bureau, Downloads, Images...).
2. Indexe automatiquement chaque fichier cree/modifie.
3. Ouvre une barre de recherche au clic.
4. Option IA locale (Ollama) pour resumes docs/photos.

## Installation propre (Windows)

Depuis `C:\Users\andrz\tridossier` :

```powershell
python -m venv .venv
.\.venv\Scripts\python -m pip install -e .
.\.venv\Scripts\python -m tridossier install-clean --project-root "." --watch-root "$env:USERPROFILE\Documents" --watch-root "$env:USERPROFILE\Desktop" --watch-root "$env:USERPROFILE\Downloads" --watch-root "$env:USERPROFILE\Pictures"
.\.venv\Scripts\python -m tridossier reindex --no-ai --reset-db
.\.venv\Scripts\pythonw -m tridossier daemon
```

Raccourcis crees :
- Bureau : `TriDossier Recherche.vbs`
- Bureau : `TriDossier Reindex.cmd`
- Demarrage Windows : `TriDossier.vbs`

## Commandes utiles

```powershell
# Etat du systeme
.\.venv\Scripts\python -m tridossier status

# Recherche CLI
.\.venv\Scripts\python -m tridossier search --db "$env:APPDATA\TriDossier\tridossier.db" --query "facture bouygues"

# Interface recherche
.\.venv\Scripts\pythonw -m tridossier search-ui

# Reindex complete
.\.venv\Scripts\python -m tridossier reindex --no-ai

# Activer / configurer Ollama
.\.venv\Scripts\python -m tridossier enable-ai --text-model qwen2.5:3b-instruct --vision-model moondream

# Generer des resumes IA sur l'existant (par lots)
.\.venv\Scripts\python -m tridossier enrich-ai --limit 30 --category documents
.\.venv\Scripts\python -m tridossier enrich-ai --limit 20 --category images
```

## Notes

- Modeles locaux : `qwen2.5:3b-instruct` (texte) + `moondream` (images). `llava:7b` est aussi dispo.
- Sans Ollama, le contenu des fichiers reste indexe et searchable.
- Les dossiers techniques (`node_modules`, `.git`, `.venv`...) sont ignores.
- Logs daemon : `%APPDATA%\TriDossier\daemon.log`
