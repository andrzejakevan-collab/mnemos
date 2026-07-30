from __future__ import annotations

import argparse
from pathlib import Path

from tridossier.config import AppConfig, default_config_path, default_db_path
from tridossier.daemon import run_daemon
from tridossier.indexer import index_folder
from tridossier.organizer import organize_folder
from tridossier.search import search_documents
from tridossier.search_ui import launch_search_ui
from tridossier.service import stop_daemon
from tridossier.status import print_status
from tridossier.windows_setup import create_windows_launchers, install_clean_windows


def _cmd_organize(args: argparse.Namespace) -> None:
    stats = organize_folder(
        source=Path(args.source),
        target=Path(args.target),
        move=not args.copy,
    )
    print("Tri termine")
    print(f" - Fichiers analyses: {stats['processed']}")
    print(f" - Deplaces: {stats['moved']}")
    print(f" - Copies: {stats['copied']}")
    print(f" - Ignores: {stats['skipped']}")


def _cmd_index(args: argparse.Namespace) -> None:
    stats = index_folder(
        root=Path(args.root),
        db_path=Path(args.db),
        ai_enabled=args.ai,
        ai_endpoint=args.ai_endpoint,
        ai_text_model=args.ai_text_model,
        ai_vision_model=args.ai_vision_model,
    )
    print("Indexation terminee")
    print(f" - Scannes: {stats['scanned']}")
    print(f" - Nouveaux indexes: {stats['indexed']}")
    print(f" - Mis a jour: {stats['updated']}")
    print(f" - Ignores: {stats.get('skipped', 0)}")
    print(f" - Erreurs: {stats['errors']}")
    if args.ai:
        print(f" - Resumes IA generes: {stats['ai_summaries']}")


def _cmd_search(args: argparse.Namespace) -> None:
    results = search_documents(db_path=Path(args.db), query=args.query, limit=args.limit)
    if not results:
        print("Aucun resultat.")
        return

    print(f"{len(results)} resultat(s) :")
    for i, row in enumerate(results, start=1):
        print(f"\n[{i}] {row['filename']} ({row['category']})")
        print(f"Score: {row['score']:.3f}")
        print(f"Path : {row['path']}")
        if row["ai_summary"]:
            print(_safe_console(f"Resume IA: {row['ai_summary']}"))
        if row["snippet"]:
            print(_safe_console(f"Extrait: {row['snippet']}"))


def _safe_console(text: str) -> str:
    import sys

    encoding = getattr(sys.stdout, "encoding", None) or "utf-8"
    return text.encode(encoding, errors="replace").decode(encoding)


def _load_config_or_exit(config_path: str | None) -> AppConfig:
    path = Path(config_path).resolve() if config_path else default_config_path()
    return AppConfig.load(path)


def _cmd_search_ui(args: argparse.Namespace) -> None:
    cfg = _load_config_or_exit(args.config)
    launch_search_ui(Path(cfg.db_path))


def _cmd_daemon(args: argparse.Namespace) -> None:
    cfg = _load_config_or_exit(args.config)
    run_daemon(cfg, do_initial_scan=args.initial_scan)


def _cmd_stop(args: argparse.Namespace) -> None:
    result = stop_daemon()
    print(result["message"])


def _cmd_reindex(args: argparse.Namespace) -> None:
    cfg = _load_config_or_exit(args.config)
    ai_enabled = cfg.ai_enabled and not args.no_ai
    if args.ai:
        ai_enabled = True

    db_path = Path(cfg.db_path)
    if args.reset_db:
        from tridossier.indexer import reset_database

        print(f"Reset de la base: {db_path}")
        reset_database(db_path)

    total = {
        "scanned": 0,
        "indexed": 0,
        "updated": 0,
        "skipped": 0,
        "errors": 0,
        "ai_summaries": 0,
    }
    print(f"Reindexation (IA={'oui' if ai_enabled else 'non'})", flush=True)
    for root in cfg.watch_roots:
        root_path = Path(root)
        if not root_path.exists():
            print(f"Ignore (introuvable): {root}", flush=True)
            continue
        print(f"\n>> {root_path}", flush=True)
        stats = index_folder(
            root=root_path,
            db_path=db_path,
            ai_enabled=ai_enabled,
            ai_endpoint=cfg.ai_endpoint,
            ai_text_model=cfg.ai_text_model,
            ai_vision_model=cfg.ai_vision_model,
        )
        for k in total:
            total[k] += stats.get(k, 0)
        print(
            f"   scannes={stats['scanned']} nouveaux={stats['indexed']} "
            f"maj={stats['updated']} ignores={stats.get('skipped', 0)} "
            f"erreurs={stats['errors']}",
            flush=True,
        )

    print("\nReindexation terminee", flush=True)
    print(f" - Scannes: {total['scanned']}", flush=True)
    print(f" - Nouveaux indexes: {total['indexed']}", flush=True)
    print(f" - Mis a jour: {total['updated']}", flush=True)
    print(f" - Ignores: {total['skipped']}", flush=True)
    print(f" - Erreurs: {total['errors']}", flush=True)
    print(f" - Resumes IA generes: {total['ai_summaries']}", flush=True)


def _cmd_status(args: argparse.Namespace) -> None:
    cfg_path = Path(args.config).resolve() if args.config else None
    print_status(cfg_path)


def _cmd_enable_ai(args: argparse.Namespace) -> None:
    cfg_path = Path(args.config).resolve() if args.config else default_config_path()
    cfg = AppConfig.load(cfg_path)
    cfg.ai_enabled = not args.disable
    if args.text_model:
        cfg.ai_text_model = args.text_model
    if args.vision_model:
        cfg.ai_vision_model = args.vision_model
    if args.endpoint:
        cfg.ai_endpoint = args.endpoint
    cfg.save(cfg_path)
    print(f"IA locale: {'activee' if cfg.ai_enabled else 'desactivee'}")
    print(f" - Config: {cfg_path}")
    print(f" - Endpoint: {cfg.ai_endpoint}")
    print(f" - Texte: {cfg.ai_text_model}")
    print(f" - Vision: {cfg.ai_vision_model}")
    print("Redemarre le daemon pour appliquer (ou redemarre le PC).")


def _cmd_enrich_ai(args: argparse.Namespace) -> None:
    from tridossier.indexer import enrich_ai_summaries

    cfg = _load_config_or_exit(args.config)
    categories = args.category if args.category else None
    print(f"Enrichissement IA (limit={args.limit})...", flush=True)
    stats = enrich_ai_summaries(
        db_path=Path(cfg.db_path),
        ai_endpoint=cfg.ai_endpoint,
        ai_text_model=cfg.ai_text_model,
        ai_vision_model=cfg.ai_vision_model,
        limit=args.limit,
        categories=categories,
    )
    print("\nEnrichissement termine", flush=True)
    print(f" - Candidats: {stats['candidates']}", flush=True)
    print(f" - Enrichis: {stats['enriched']}", flush=True)
    print(f" - Manquants: {stats['missing']}", flush=True)
    print(f" - Erreurs: {stats['errors']}", flush=True)


def _cmd_setup_windows(args: argparse.Namespace) -> None:
    cfg_path = Path(args.config).resolve() if args.config else default_config_path()
    cfg = AppConfig.load(cfg_path)
    if args.watch_root:
        cfg.watch_roots = [str(Path(p).resolve()) for p in args.watch_root]
    if args.ai:
        cfg.ai_enabled = True
    cfg.save(cfg_path)

    launchers = create_windows_launchers(
        project_root=Path(args.project_root).resolve(), config_path=cfg_path
    )
    print("Setup Windows termine")
    print(f" - Config: {launchers['config_path']}")
    print(f" - Demarrage auto: {launchers['startup_cmd']}")
    print(f" - Raccourci recherche: {launchers['search_cmd']}")
    print(f" - Raccourci reindex: {launchers['reindex_cmd']}")


def _cmd_install_clean(args: argparse.Namespace) -> None:
    cfg_path = Path(args.config).resolve() if args.config else default_config_path()
    cfg = AppConfig.load(cfg_path)
    if args.watch_root:
        cfg.watch_roots = [str(Path(p).resolve()) for p in args.watch_root]
    if args.ai:
        cfg.ai_enabled = True
    if args.no_ai:
        cfg.ai_enabled = False
    cfg.save(cfg_path)

    output = install_clean_windows(
        project_root=Path(args.project_root).resolve(), config_path=cfg_path
    )
    print("Installation propre terminee")
    print(f" - Config: {output['config_path']}")
    print(f" - Auto-demarrage: {output['startup_launcher']}")
    print(f" - Recherche (bureau): {output['desktop_search_launcher']}")
    print(f" - Reindex (bureau): {output['desktop_reindex_launcher']}")
    print(f" - Pause (bureau): {output['desktop_stop_launcher']}")
    print(f" - Fichiers internes: {output['bin_dir']}")


def build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(
        prog="tridossier",
        description="Tri, indexation et recherche intelligente de dossiers locaux.",
    )
    sub = parser.add_subparsers(dest="command", required=True)

    p_organize = sub.add_parser("organize", help="Trie automatiquement les fichiers.")
    p_organize.add_argument("--source", required=True, help="Dossier source a trier.")
    p_organize.add_argument("--target", required=True, help="Dossier destination organise.")
    p_organize.add_argument(
        "--copy",
        action="store_true",
        help="Copie au lieu de deplacer les fichiers.",
    )
    p_organize.set_defaults(func=_cmd_organize)

    p_index = sub.add_parser("index", help="Indexe le contenu des fichiers.")
    p_index.add_argument("--root", required=True, help="Dossier racine a indexer.")
    p_index.add_argument(
        "--db",
        default=str(default_db_path()),
        help="Chemin vers la base SQLite.",
    )
    p_index.add_argument("--ai", action="store_true", help="Active les resumes IA locaux via Ollama.")
    p_index.add_argument("--ai-endpoint", default="http://127.0.0.1:11434", help="URL locale Ollama.")
    p_index.add_argument(
        "--ai-text-model",
        default="qwen2.5:3b-instruct",
        help="Modele local pour resumer les documents texte.",
    )
    p_index.add_argument(
        "--ai-vision-model",
        default="moondream",
        help="Modele local vision pour decrire les images.",
    )
    p_index.set_defaults(func=_cmd_index)

    p_search = sub.add_parser("search", help="Recherche des documents pertinents.")
    p_search.add_argument(
        "--db",
        default=str(default_db_path()),
        help="Chemin vers la base SQLite.",
    )
    p_search.add_argument("--query", required=True, help="Requete en langage naturel.")
    p_search.add_argument("--limit", type=int, default=10, help="Nombre max de resultats.")
    p_search.set_defaults(func=_cmd_search)

    p_search_ui = sub.add_parser("search-ui", help="Ouvre l'interface de recherche.")
    p_search_ui.add_argument("--config", default=None, help="Chemin vers le fichier de configuration.")
    p_search_ui.set_defaults(func=_cmd_search_ui)

    p_daemon = sub.add_parser("daemon", help="Surveille les dossiers et reindexe automatiquement.")
    p_daemon.add_argument("--config", default=None, help="Chemin vers le fichier de configuration.")
    p_daemon.add_argument(
        "--initial-scan",
        action="store_true",
        help="Lance un scan complet au demarrage du daemon.",
    )
    p_daemon.set_defaults(func=_cmd_daemon)

    p_stop = sub.add_parser("stop", help="Met en pause / arrete le daemon TriDossier.")
    p_stop.set_defaults(func=_cmd_stop)

    p_reindex = sub.add_parser("reindex", help="Reindexe tous les dossiers de la configuration.")
    p_reindex.add_argument("--config", default=None, help="Chemin vers le fichier de configuration.")
    p_reindex.add_argument("--no-ai", action="store_true", help="Force l'indexation sans resumes IA.")
    p_reindex.add_argument("--ai", action="store_true", help="Force l'indexation avec resumes IA.")
    p_reindex.add_argument(
        "--reset-db",
        action="store_true",
        help="Supprime et recree la base avant reindexation.",
    )
    p_reindex.set_defaults(func=_cmd_reindex)

    p_status = sub.add_parser("status", help="Affiche l'etat du systeme TriDossier.")
    p_status.add_argument("--config", default=None, help="Chemin vers le fichier de configuration.")
    p_status.set_defaults(func=_cmd_status)

    p_enable = sub.add_parser("enable-ai", help="Active/desactive l'IA locale dans la config.")
    p_enable.add_argument("--config", default=None, help="Chemin vers le fichier de configuration.")
    p_enable.add_argument("--disable", action="store_true", help="Desactive l'IA.")
    p_enable.add_argument("--endpoint", default=None, help="URL Ollama.")
    p_enable.add_argument("--text-model", default=None, help="Modele texte.")
    p_enable.add_argument("--vision-model", default=None, help="Modele vision.")
    p_enable.set_defaults(func=_cmd_enable_ai)

    p_enrich = sub.add_parser(
        "enrich-ai",
        help="Genere des resumes IA pour les fichiers deja indexes sans resume.",
    )
    p_enrich.add_argument("--config", default=None, help="Chemin vers le fichier de configuration.")
    p_enrich.add_argument("--limit", type=int, default=30, help="Nombre max de fichiers a enrichir.")
    p_enrich.add_argument(
        "--category",
        action="append",
        help="Filtrer par categorie (documents, images...). Repetable.",
    )
    p_enrich.set_defaults(func=_cmd_enrich_ai)

    p_setup = sub.add_parser(
        "setup-windows",
        help="Prepare demarrage auto + raccourci recherche sur Windows.",
    )
    p_setup.add_argument("--project-root", default=".", help="Racine du projet contenant .venv.")
    p_setup.add_argument("--config", default=None, help="Chemin vers le fichier de configuration.")
    p_setup.add_argument("--watch-root", action="append", help="Dossier a surveiller (option repetable).")
    p_setup.add_argument("--ai", action="store_true", help="Active l'IA locale dans la configuration.")
    p_setup.set_defaults(func=_cmd_setup_windows)

    p_clean = sub.add_parser(
        "install-clean",
        help="Installe une version Windows propre (lanceurs silencieux + auto-start).",
    )
    p_clean.add_argument("--project-root", default=".", help="Racine du projet contenant .venv.")
    p_clean.add_argument("--config", default=None, help="Chemin vers le fichier de configuration.")
    p_clean.add_argument("--watch-root", action="append", help="Dossier a surveiller (option repetable).")
    p_clean.add_argument("--ai", action="store_true", help="Active l'IA locale dans la configuration.")
    p_clean.add_argument("--no-ai", action="store_true", help="Desactive l'IA locale dans la configuration.")
    p_clean.set_defaults(func=_cmd_install_clean)

    return parser


def main() -> None:
    parser = build_parser()
    args = parser.parse_args()
    args.func(args)
