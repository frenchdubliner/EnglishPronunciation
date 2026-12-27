"""Which model tokens count as each expected phoneme.

The model was trained on American eSpeak labels, so it never outputs some RP symbols: a native
RP /ɒ/ is recognised as ɔ, ɑː or ʌ, and /əʊ/ as oʊ. Requiring the exact token would fail native
speakers. The alternatives below were chosen from what the model outputs for native recordings
of both accents, and leave out contrasts that learners must make, such as ɪ and iː.

Every symbol that g2p.py can produce must be listed; anything else is rejected.
"""

from __future__ import annotations

from collections.abc import Iterable, Sequence

from app.contracts.common import Accent

_SHARED = {
    # Consonants
    "b": "b",
    "d": "d",
    "dʒ": "dʒ",
    "f": "f",
    "h": "h",
    "j": "j",
    "k": "k kh kʰ",  # kh, kʰ: aspirated, which is normal in English
    "l": "l ɫ",
    "m": "m",
    "n": "n",
    "n̩": "n̩ n",
    "p": "p ph pʰ",
    "r": "r ɹ",
    "s": "s",
    "t": "t th tʰ ɾ ʔ",
    "tʃ": "tʃ",
    "v": "v",
    "w": "w",
    "x": "x χ k",
    "z": "z",
    "ð": "ð",
    "ŋ": "ŋ",
    "ɡ": "ɡ",
    "ɹ": "ɹ",
    "ɾ": "ɾ t d",
    "ʃ": "ʃ",
    "ʒ": "ʒ",
    "ʔ": "ʔ t",
    "θ": "θ",
    # Vowels
    "aɪ": "aɪ",
    "aɪə": "aɪə aɪɚ aɪ",
    "aɪɚ": "aɪɚ aɪə aɪ",
    "aʊ": "aʊ",
    "eɪ": "eɪ",
    "i": "i iː",
    "iə": "iə ɪɹ i iː ɪ ə",
    "iː": "iː i",
    "uː": "uː u",
    "æ": "æ",
    "ɔ": "ɔ ɔː ɑː ɑ",
    "ɔɪ": "ɔɪ oɪ ɔø",
    "ə": "ə ɐ",
    "əl": "əl l",
    "ɐ": "ɐ ə ʌ",
    "ɛ": "ɛ",
    "ɜː": "ɜː ɚ",
    "ɪ": "ɪ ᵻ",
    "ʊ": "ʊ",
    "ʌ": "ʌ ɐ",
    "ᵻ": "ᵻ ɪ ə",
    # Only in a few borrowed words
    "iːː": "iːː iː",
    "nʲ": "nʲ ɲ n",
    "o": "o oː oʊ",
    "ɑ̃": "ɑ̃ ɑː ɔ",
    "ɔ̃": "ɔ̃ ɔː ɔ",
    "ɛː": "ɛː ɛ",
    "ɡʲ": "ɡʲ ɡ",
    "ɪː": "ɪː ɪ",
    "ɬ": "ɬ l",
}

_BY_ACCENT = {
    Accent.EN_GB_RP: {
        "eə": "eə ɛɹ ɛː ɛ",
        "iə": "iə ɪɹ i iː ɪ ə ɚ",
        "ɑː": "ɑː ɑːɹ ɑ aː",
        "ɒ": "ɒ ɔ ɔː ɑː ɑ ʌ",
        "ɔː": "ɔː ɔːɹ oːɹ oː ɔ",
        "ə": "ə ɐ ɚ",
        "əʊ": "əʊ oʊ",
        "ɐ": "ɐ ə ʌ ɚ",
        "ɪ": "ɪ ᵻ i",  # i: the last vowel of "happy", which eSpeak writes ɪ in RP
    },
    Accent.EN_US_GA: {
        "oʊ": "oʊ oː",
        "ɑː": "ɑː ɑ a aː ɔ",
        "ɑːɹ": "ɑːɹ",
        "ɔː": "ɔː ɔ ɑː ɑ",  # many Americans pronounce "caught" like "cot"
        "ɔːɹ": "ɔːɹ oːɹ",
        "ɚ": "ɚ ɜː",
        "ɛɹ": "ɛɹ eə ɛ",
        "ɪɹ": "ɪɹ iə",
        "ʊɹ": "ʊɹ ʊə ɔːɹ oːɹ ɚ ɜː",
    },
}

ACCEPTED: dict[Accent, dict[str, tuple[str, ...]]] = {
    accent: {symbol: tuple(tokens.split()) for symbol, tokens in {**_SHARED, **own}.items()}
    for accent, own in _BY_ACCENT.items()
}


def accepted_tokens(
    symbols: Iterable[str], accent: Accent, vocabulary: Sequence[str]
) -> list[tuple[int, ...]]:
    """Token ids that count as each symbol. Raise ValueError on an unsupported symbol."""
    ids = {token: i for i, token in enumerate(vocabulary)}
    result = []
    for symbol in symbols:
        tokens = tuple(ids[t] for t in ACCEPTED[accent].get(symbol, ()) if t in ids)
        if not tokens:
            raise ValueError(f"Phoneme {symbol!r} is not supported for {accent}")
        result.append(tokens)
    return result
