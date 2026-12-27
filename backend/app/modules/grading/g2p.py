"""Text to phonemes with eSpeak NG, the tool that also labelled the acoustic model's training data.

The symbols therefore match the model's tokens. Exercise phonemes should come from here.
"""

from __future__ import annotations

import unicodedata
from functools import lru_cache
from threading import Lock
from typing import TYPE_CHECKING

from app.contracts.common import Accent

if TYPE_CHECKING:
    from phonemizer.backend import EspeakBackend

VOICES = {Accent.EN_GB_RP: "en-gb-x-rp", Accent.EN_US_GA: "en-us"}

_lock = Lock()  # eSpeak keeps global state


@lru_cache
def _backend(accent: Accent) -> EspeakBackend:
    import espeakng_loader
    from phonemizer.backend import EspeakBackend
    from phonemizer.backend.espeak.wrapper import EspeakWrapper

    EspeakWrapper.set_library(espeakng_loader.get_library_path())
    EspeakWrapper.set_data_path(espeakng_loader.get_data_path())
    return EspeakBackend(
        VOICES[accent],
        with_stress=False,
        language_switch="remove-flags",
        words_mismatch="ignore",
    )


def text_to_phonemes(text: str, accent: Accent) -> list[list[str]]:
    """Return IPA symbols grouped by spoken word.

    Groups can differ from the written words: "25" is spoken as two. Raise ValueError if there
    is nothing to pronounce, or for letters that eSpeak would spell out instead of reading.
    """
    for char in text:
        if char.isalpha() and not unicodedata.name(char, "").startswith("LATIN "):
            raise ValueError(f"Cannot pronounce {char!r}: only Latin letters are supported")

    from phonemizer.separator import Separator

    with _lock:
        spoken = _backend(accent).phonemize(
            [" ".join(text.split())], separator=Separator(phone=" ", word="|"), strip=True
        )
    words = [symbols for word in "|".join(spoken).split("|") if (symbols := word.split())]
    if not words:
        raise ValueError("The text contains nothing to pronounce")
    return words
