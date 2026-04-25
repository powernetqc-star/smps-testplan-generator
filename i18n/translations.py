"""Multi-language support for SMPS Test Plan Generator."""

import json
import os

_translations: dict[str, dict[str, str]] = {}
_current_lang: str = "en"

_I18N_DIR = os.path.dirname(os.path.abspath(__file__))


def load_language(lang: str) -> None:
    """Load translation file for the given language code."""
    global _current_lang, _translations
    filepath = os.path.join(_I18N_DIR, f"{lang}.json")
    if os.path.exists(filepath):
        with open(filepath, "r", encoding="utf-8") as f:
            _translations[lang] = json.load(f)
        _current_lang = lang
    else:
        _current_lang = "en"


def t(key: str) -> str:
    """Translate a key using the current language. Falls back to English, then key."""
    if _current_lang in _translations and key in _translations[_current_lang]:
        return _translations[_current_lang][key]
    if "en" in _translations and key in _translations["en"]:
        return _translations["en"][key]
    return key


def get_current_lang() -> str:
    return _current_lang


def init_translations() -> None:
    """Pre-load all available language files."""
    for lang in ["en", "ko", "zh", "vi"]:
        filepath = os.path.join(_I18N_DIR, f"{lang}.json")
        if os.path.exists(filepath):
            with open(filepath, "r", encoding="utf-8") as f:
                _translations[lang] = json.load(f)
