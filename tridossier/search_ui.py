from __future__ import annotations

import os
import subprocess
import tkinter as tk
from pathlib import Path
from tkinter import messagebox, ttk

from tridossier.search import search_documents


def _open_file(path: str) -> None:
    os.startfile(path)  # type: ignore[attr-defined]


class SearchApp:
    def __init__(self, root: tk.Tk, db_path: Path) -> None:
        self.root = root
        self.db_path = db_path
        self.results: list[dict] = []

        root.title("TriDossier")
        root.geometry("980x620")
        root.minsize(720, 480)

        self.query_var = tk.StringVar()
        frame_top = ttk.Frame(root, padding=14)
        frame_top.pack(fill=tk.X)

        ttk.Label(frame_top, text="TriDossier", font=("Segoe UI", 16, "bold")).pack(anchor=tk.W)
        ttk.Label(frame_top, text="Que cherches-tu ?").pack(anchor=tk.W, pady=(8, 0))

        entry = ttk.Entry(frame_top, textvariable=self.query_var, font=("Segoe UI", 11))
        entry.pack(fill=tk.X, pady=8)
        entry.bind("<Return>", lambda _: self.run_search())
        entry.focus_set()

        actions = ttk.Frame(frame_top)
        actions.pack(fill=tk.X)
        ttk.Button(actions, text="Rechercher", command=self.run_search).pack(side=tk.LEFT)

        self.status_var = tk.StringVar(value="Pret")
        ttk.Label(root, textvariable=self.status_var, padding=(14, 0, 14, 8)).pack(fill=tk.X)

        mid = ttk.Panedwindow(root, orient=tk.VERTICAL)
        mid.pack(fill=tk.BOTH, expand=True, padx=14, pady=4)

        list_frame = ttk.Frame(mid)
        detail_frame = ttk.Frame(mid)
        mid.add(list_frame, weight=3)
        mid.add(detail_frame, weight=2)

        self.listbox = tk.Listbox(list_frame, height=12, font=("Segoe UI", 10))
        self.listbox.pack(fill=tk.BOTH, expand=True)
        self.listbox.bind("<<ListboxSelect>>", lambda _: self.show_details())
        self.listbox.bind("<Double-1>", lambda _: self.open_selected())
        self.listbox.bind("<Return>", lambda _: self.open_selected())

        ttk.Label(detail_frame, text="Details").pack(anchor=tk.W)
        self.details = tk.Text(detail_frame, height=8, wrap=tk.WORD, font=("Segoe UI", 10))
        self.details.pack(fill=tk.BOTH, expand=True, pady=(4, 0))
        self.details.configure(state=tk.DISABLED)

        bottom = ttk.Frame(root, padding=14)
        bottom.pack(fill=tk.X)
        ttk.Button(bottom, text="Ouvrir le fichier", command=self.open_selected).pack(side=tk.LEFT)
        ttk.Button(bottom, text="Ouvrir le dossier", command=self.open_parent_folder).pack(
            side=tk.LEFT, padx=(8, 0)
        )

    def run_search(self) -> None:
        query = self.query_var.get().strip()
        if not query:
            self.status_var.set("Saisis une recherche.")
            return
        if not self.db_path.exists():
            self.status_var.set("Base introuvable. Lance d'abord l'indexation.")
            return

        try:
            self.results = search_documents(self.db_path, query, limit=50)
        except Exception as exc:
            messagebox.showerror("Erreur", f"Echec de la recherche: {exc}")
            return

        self.listbox.delete(0, tk.END)
        for item in self.results:
            label = f"{item['filename']}  ·  {item['category']}"
            self.listbox.insert(tk.END, label)

        self._set_details("")
        self.status_var.set(f"{len(self.results)} resultat(s)")
        if self.results:
            self.listbox.selection_set(0)
            self.show_details()

    def _set_details(self, text: str) -> None:
        self.details.configure(state=tk.NORMAL)
        self.details.delete("1.0", tk.END)
        self.details.insert("1.0", text)
        self.details.configure(state=tk.DISABLED)

    def show_details(self) -> None:
        result = self._selected_result()
        if result is None:
            self._set_details("")
            return
        lines = [
            f"Fichier : {result['filename']}",
            f"Categorie : {result['category']}",
            f"Chemin : {result['path']}",
            f"Score : {result['score']:.3f}",
            "",
        ]
        if result.get("ai_summary"):
            lines.append(f"Resume IA :\n{result['ai_summary']}\n")
        if result.get("snippet"):
            lines.append(f"Extrait :\n{result['snippet']}")
        self._set_details("\n".join(lines))

    def _selected_result(self) -> dict | None:
        selection = self.listbox.curselection()
        if not selection:
            return None
        idx = selection[0]
        if idx < 0 or idx >= len(self.results):
            return None
        return self.results[idx]

    def open_selected(self) -> None:
        result = self._selected_result()
        if result is None:
            return
        if not Path(result["path"]).exists():
            messagebox.showwarning("Introuvable", "Ce fichier n'existe plus sur le disque.")
            return
        _open_file(result["path"])

    def open_parent_folder(self) -> None:
        result = self._selected_result()
        if result is None:
            return
        parent = Path(result["path"]).parent
        subprocess.Popen(["explorer", str(parent)])


def launch_search_ui(db_path: Path) -> None:
    root = tk.Tk()
    SearchApp(root, db_path=db_path)
    root.mainloop()
