"""Premiers tests : indexation d'un dossier temporaire et recherche plein texte.

Lancer avec : python -m unittest discover -s tests
"""

import tempfile
import unittest
from pathlib import Path

from tridossier.indexer import index_folder
from tridossier.search import normalize_fts_query, search_documents


class NormalizeFtsQueryTest(unittest.TestCase):
    def test_phrase_naturelle_devient_requete_prefixe(self):
        self.assertEqual(
            normalize_fts_query("facture assurance"),
            "facture* OR assurance*",
        )

    def test_requete_vide_ou_trop_courte(self):
        self.assertEqual(normalize_fts_query(""), "")
        self.assertEqual(normalize_fts_query("a b"), "")


class IndexAndSearchTest(unittest.TestCase):
    def test_indexation_puis_recherche_retrouve_le_bon_fichier(self):
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp) / "docs"
            root.mkdir()
            (root / "facture-assurance.txt").write_text(
                "Facture assurance habitation 2026, montant 120 euros.",
                encoding="utf-8",
            )
            (root / "recette.txt").write_text(
                "Recette de cookies au chocolat et beurre demi-sel.",
                encoding="utf-8",
            )
            db_path = Path(tmp) / "index.db"

            stats = index_folder(root, db_path, ai_enabled=False)
            self.assertEqual(stats["errors"], 0)
            self.assertEqual(stats["indexed"], 2)

            results = search_documents(db_path, "facture assurance")
            self.assertTrue(results, "aucun résultat pour « facture assurance »")
            self.assertEqual(results[0]["filename"], "facture-assurance.txt")

            results = search_documents(db_path, "cookies chocolat")
            self.assertTrue(results, "aucun résultat pour « cookies chocolat »")
            self.assertEqual(results[0]["filename"], "recette.txt")

    def test_recherche_sans_resultat(self):
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp) / "docs"
            root.mkdir()
            (root / "note.txt").write_text("Une note sans rapport.", encoding="utf-8")
            db_path = Path(tmp) / "index.db"
            index_folder(root, db_path, ai_enabled=False)
            self.assertEqual(search_documents(db_path, "xylophone quantique"), [])


if __name__ == "__main__":
    unittest.main()
