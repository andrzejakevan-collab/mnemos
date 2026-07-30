from __future__ import annotations

import base64
import time
from pathlib import Path

import requests


class LocalAISummarizer:
    def __init__(
        self,
        endpoint: str = "http://127.0.0.1:11434",
        text_model: str = "qwen2.5:3b-instruct",
        vision_model: str = "moondream",
        timeout_seconds: int = 180,
    ) -> None:
        self.endpoint = endpoint.rstrip("/")
        self.text_model = text_model
        self.vision_model = vision_model
        self.timeout_seconds = timeout_seconds
        self._available: bool | None = None
        self._available_checked_at: float = 0.0

    def is_available(self, force: bool = False) -> bool:
        now = time.time()
        # Ne garde un "False" en cache que 20s (Ollama peut etre occupe).
        if (
            not force
            and self._available is not None
            and (self._available or now - self._available_checked_at < 20)
        ):
            if self._available:
                return True
            if now - self._available_checked_at < 20:
                return False

        try:
            response = requests.get(f"{self.endpoint}/api/tags", timeout=8)
            self._available = response.ok
        except Exception:
            self._available = False
        self._available_checked_at = now
        return self._available

    def _generate(self, model: str, prompt: str, images: list[str] | None = None) -> str:
        if not self.is_available():
            # Retry une fois si Ollama etait occupe.
            if not self.is_available(force=True):
                return ""

        payload: dict = {
            "model": model,
            "prompt": prompt,
            "stream": False,
            "options": {"temperature": 0.1},
        }
        if images:
            payload["images"] = images

        response = requests.post(
            f"{self.endpoint}/api/generate",
            json=payload,
            timeout=self.timeout_seconds,
        )
        response.raise_for_status()
        data = response.json()
        return (data.get("response") or "").strip()

    def summarize_text(self, filename: str, text: str) -> str:
        text = text.strip()
        if not text:
            return ""

        sample = text[:6000]
        prompt = (
            "Tu es un assistant qui indexe des fichiers. "
            "Fais un resume court (2-4 phrases) en francais du document, "
            "avec mots-cles utiles pour la recherche. "
            "Sois factuel, sans invention.\n\n"
            f"Nom du fichier: {filename}\n\n"
            f"Contenu:\n{sample}"
        )
        return self._generate(self.text_model, prompt)

    def describe_image(self, path: Path) -> str:
        try:
            image_bytes = path.read_bytes()
        except Exception:
            return ""

        if len(image_bytes) > 8 * 1024 * 1024:
            return path.stem.replace("_", " ").replace("-", " ")

        img_b64 = base64.b64encode(image_bytes).decode("ascii")
        prompt = (
            "Decris cette image en francais pour un moteur de recherche de fichiers. "
            "Donne 2-4 phrases avec objets visibles, contexte, texte lisible eventuel, "
            "et mots-cles utiles. N'invente pas."
        )
        return self._generate(self.vision_model, prompt, images=[img_b64])
