# Contributing to Mnemos

Merci de vouloir contribuer 🙌  
Mnemos vise un outil **simple, local, fiable** pour retrouver ses fichiers.

## Ligne directrice produit

1. **Local-first** : aucune dépendance cloud obligatoire.
2. **Simple avant smart** : l’indexation/recherche doit marcher sans IA.
3. **IA optionnelle** : Ollama est un bonus, jamais un prérequis.
4. **Respect de la machine** : éviter les scans trop lourds, timeouts, locks DB.
5. **Multi-utilisateur** : pas de chemins perso hardcodés (`C:\Users\...`).
6. **Windows prioritaire**, Linux/macOS supportés autant que possible.

## Avant de coder

```bash
python -m venv .venv
# Windows
.\.venv\Scripts\python -m pip install -e .
# Unix
.venv/bin/python -m pip install -e .
```

Vérifie rapidement :
```bash
python -m tridossier status
python -m tridossier --help
```

## Branches & PRs

- Branche de travail : `cursor/<description-courte>` ou `feat/<...>`, `fix/<...>`
- 1 PR = 1 intention claire
- Décrire : problème, solution, comment tester
- Ne pas committer : `.venv/`, `*.db`, logs, secrets, configs personnelles

## Style de code

- Python 3.10+
- Garder les modules petits et ciblés (`indexer`, `daemon`, `search`, `paths`…)
- Préférer la robustesse (try/except localisés, messages utiles) à la magie
- Pas de refacto massif hors-sujet dans une PR feature/fix
- Commentaires seulement si le “pourquoi” n’est pas évident

## Zones sensibles

| Zone | Attention |
|---|---|
| `indexer.py` / SQLite FTS | locks, migrations, perf |
| `daemon.py` | single-instance, debounce, logs |
| `local_ai.py` | timeouts Ollama, fallback si offline |
| `windows_setup.py` | chemins OneDrive / Startup |
| `paths.py` | portabilité OS |

## Tests manuels minimum

Selon le changement :
- [ ] `status` OK
- [ ] index/reindex d’un petit dossier de test
- [ ] recherche CLI trouve un fichier connu
- [ ] `search-ui` s’ouvre
- [ ] `stop` / `daemon` fonctionnent
- [ ] si IA : `enable-ai` + 1 `enrich-ai --limit 1`

## Communication

- Issues : bug / idée / question, une par sujet
- Français ou anglais OK
- Sois concret (OS, commande, extrait de log)

## Roadmap utile (idées)

- OCR pour scans/photos texte
- Meilleure UI (thème, preview)
- Package `.exe` Windows
- Ignore lists configurables
- Enrichissement IA en file d’attente non bloquante

Bienvenue à bord.
