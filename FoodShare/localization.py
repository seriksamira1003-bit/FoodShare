"""Translation router. The three language dictionaries live in separate files.

Usage: tr('save', 'kk'), translate_error(message, 'ru'), get_faq('en').
Do not add interface text here: edit languages/kk.py, ru.py and en.py instead.
"""
from __future__ import annotations

import re

from languages import en, kk, ru

LANGS = ('kk', 'ru', 'en')
_MODULES = {'kk': kk, 'ru': ru, 'en': en}

# Compatibility views assembled from separate files, not a second copy of texts.
TEXT = {key: tuple(_MODULES[lang].TEXT[key] for lang in LANGS) for key in kk.TEXT}
ERRORS = {key: tuple(_MODULES[lang].ERRORS[key] for lang in LANGS) for key in kk.ERRORS}


def tr(key: str, lang: str = 'kk') -> str:
    """Return a UI label, falling back to Kazakh for an unknown language."""
    module = _MODULES.get(lang, kk)
    return module.TEXT.get(key, kk.TEXT.get(key, key))


def translate_error(message: str, lang: str = 'kk') -> str:
    """Translate known errors without exposing internal database/HTTP details."""
    remaining = re.fullmatch(r'Only (\d+) servings remain\.', message)
    if remaining:
        return tr('only_remaining', lang).format(quantity=remaining.group(1))
    return _MODULES.get(lang, kk).ERRORS.get(message, tr('generic_error', lang))


def get_faq(lang: str = 'kk') -> list[dict[str, str]]:
    """Return independent question/answer records for the offline guide."""
    return [dict(item) for item in _MODULES.get(lang, kk).FAQ]
