"""Simple, dependency-free translation service.

UI text is looked up by key so nothing is hard-coded in Python. Dari (``fa``)
is the primary language and is right-to-left; English (``en``) is the fallback.
Pashto can be added later by dropping a ``ps.json`` file next to the others.
"""

from __future__ import annotations

import json
import logging
from functools import lru_cache
from pathlib import Path

logger = logging.getLogger(__name__)

RTL_LANGUAGES = {"fa", "ps", "ar"}
_DATA_DIR = Path(__file__).resolve().parents[2] / "localization_data"


@lru_cache(maxsize=8)
def _load_language(language: str) -> dict[str, str]:
    path = _DATA_DIR / f"{language}.json"
    if not path.exists():
        return {}
    try:
        return json.loads(path.read_text(encoding="utf-8"))
    except (OSError, json.JSONDecodeError):
        logger.warning("Could not load translations for '%s'", language)
        return {}


class Translator:
    def __init__(self, language: str = "fa", fallback: str = "en") -> None:
        self.language = language
        self.fallback = fallback

    @property
    def is_rtl(self) -> bool:
        return self.language in RTL_LANGUAGES

    def set_language(self, language: str) -> None:
        self.language = language

    def t(self, key: str, default: str | None = None) -> str:
        primary = _load_language(self.language)
        if key in primary:
            return primary[key]
        fallback = _load_language(self.fallback)
        if key in fallback:
            return fallback[key]
        return default if default is not None else key

    __call__ = t


_default = Translator()


def get_translator() -> Translator:
    return _default
