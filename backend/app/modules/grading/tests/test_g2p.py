import pytest

from app.contracts.common import Accent
from app.modules.grading.g2p import text_to_phonemes
from app.modules.grading.phonemes import ACCEPTED

pytest.importorskip("phonemizer")
pytest.importorskip("espeakng_loader")

RP, GA = Accent.EN_GB_RP, Accent.EN_US_GA


@pytest.mark.parametrize(
    ("word", "rp", "ga"),
    [
        ("car", "k ɑː", "k ɑːɹ"),
        ("bath", "b ɑː θ", "b æ θ"),
        ("lot", "l ɒ t", "l ɑː t"),
        ("goat", "ɡ əʊ t", "ɡ oʊ t"),
        ("water", "w ɔː t ɐ", "w ɔː ɾ ɚ"),
    ],
)
def test_accents_differ(word: str, rp: str, ga: str) -> None:
    assert text_to_phonemes(word, RP) == [rp.split()]
    assert text_to_phonemes(word, GA) == [ga.split()]


def test_sentence_is_grouped_by_word() -> None:
    words = text_to_phonemes("  Hello,\nworld! -- Yes. ", GA)
    assert [len(w) for w in words] == [4, 4, 3]
    assert len(text_to_phonemes("25", GA)) == 2


@pytest.mark.parametrize("accent", Accent)
def test_all_symbols_are_supported(accent: Accent) -> None:
    text = """The quick brown fox jumps over the lazy dog. She sells sea shells; measure the
    beige garage. Judge church thing this. Near square cure fire hour player lower royal.
    Boy cow my day go law. Button mountain little bottle city party. Loch Bach naïve café.
    Nurse letter comma happy foot goose fleece kit dress trap strut. Welsh Llanelli, bonbon,
    25 pounds 3.14 $5 10:30 a.m. A B C D E F G H I J K L M N O P Q R S T U V W X Y Z"""
    symbols = {symbol for word in text_to_phonemes(text, accent) for symbol in word}
    assert len(symbols) > 40
    assert symbols <= ACCEPTED[accent].keys()


@pytest.mark.parametrize("text", ["", "  ", "...", "Привет", "say 日本"])
def test_unpronounceable_text_is_rejected(text: str) -> None:
    with pytest.raises(ValueError):
        text_to_phonemes(text, RP)
