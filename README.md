# Mnemos

> Your files, remembered.  
> Retrouve n’importe quel document ou photo en demandant simplement de quoi il parle.

**Mnemos** est un moteur de recherche personnel **100 % local** pour ton PC.  
Il indexe automatiquement tes dossiers, résume (optionnellement) docs et images avec une IA locale, puis te rend le bon fichier en une recherche.

Ancien nom de code : `tridossier` (le module Python / CLI garde ce nom pour la stabilité).

## Pourquoi Mnemos ?

Comme un bot de référencement… mais pour **ton** explorateur de fichiers :
- tu enregistres un fichier → il est indexé
- tu cherches “facture assurance 2023” ou “photo voiture bleue” → il te le retrouve
- rien n’est envoyé dans le cloud (sauf si tu configures autrement)

## Fonctionnalités

- Surveillance automatique (Documents, Bureau, Downloads, Images, OneDrive…)
- Index plein texte (SQLite FTS5)
- Interface de recherche desktop
- IA locale optionnelle via [Ollama](https://ollama.com/) (résumés docs + description d’images)
- Intégration Windows (démarrage auto + raccourcis)

## Prérequis

- Python 3.10+
- (Optionnel) Ollama pour les résumés IA

## Installation rapide

```bash
git clone https://github.com/andrzejakevan-collab/mnemos.git
cd mnemos
python -m venv .venv
```

### Windows (PowerShell)

```powershell
.\.venv\Scripts\python -m pip install -e .
.\.venv\Scripts\python -m tridossier install-clean --project-root "."
.\.venv\Scripts\python -m tridossier reindex --no-ai
.\.venv\Scripts\pythonw -m tridossier daemon
```

Raccourcis créés :
- `TriDossier Recherche` — barre de recherche
- `TriDossier Reindex` — scan complet
- `TriDossier Pause` — stoppe le daemon

### Linux / macOS

```bash
.venv/bin/python -m pip install -e .
.venv/bin/python -m tridossier reindex --no-ai
.venv/bin/python -m tridossier daemon
.venv/bin/python -m tridossier search-ui
```

> **Linux** : l'interface de recherche (`search-ui`) utilise `tkinter`, absent de
> certaines installations Python. Si elle ne démarre pas, installe le paquet système
> correspondant, par exemple `sudo apt install python3-tk` (Debian/Ubuntu).
> Les dépendances Python sont déclarées uniquement dans `pyproject.toml`.

## Commandes utiles

```bash
python -m tridossier status
python -m tridossier search --query "facture assurance"
python -m tridossier search-ui
python -m tridossier stop          # pause
python -m tridossier daemon        # reprise
python -m tridossier enable-ai --text-model qwen2.5:3b-instruct --vision-model moondream
python -m tridossier enrich-ai --limit 30 --category documents
```

Modèles Ollama recommandés :
```bash
ollama pull qwen2.5:3b-instruct
ollama pull moondream
```

## Configuration

Créée automatiquement :
- Windows : `%APPDATA%\TriDossier\config.json`
- Linux/macOS : `~/.tridossier/config.json`

Exemple : [`config.example.json`](config.example.json)

## Confidentialité

- Index et config restent locaux
- IA optionnelle via Ollama sur `127.0.0.1`
- Aucun compte / cloud requis

## Contribuer

Voir [`CONTRIBUTING.md`](CONTRIBUTING.md) pour la ligne directrice collaborateurs.

## Licence

MIT — voir [`LICENSE`](LICENSE)
