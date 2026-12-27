"""These run without the ML packages."""

import json
import subprocess
import sys
from pathlib import Path

import pytest

from app.contracts.common import Accent
from app.modules.grading.phonemes import ACCEPTED, accepted_tokens

VOCABULARY = json.loads((Path(__file__).parent / "vocab.json").read_text(encoding="utf-8"))


def test_service_is_built_without_ml_packages() -> None:
    code = """
import sys
for name in ("torch", "torchaudio", "transformers", "numpy", "scipy", "soundfile",
             "phonemizer", "espeakng_loader"):
    sys.modules[name] = None  # makes `import name` fail
from app.core.config import Settings
from app.modules.grading import speech_grader
from app.modules.grading.service import GradingService
GradingService(Settings(_env_file=None))
"""
    root = Path(__file__).resolve().parents[4]
    done = subprocess.run([sys.executable, "-c", code], cwd=root, capture_output=True, text=True)
    assert done.returncode == 0, done.stderr


@pytest.mark.parametrize("accent", Accent)
def test_every_listed_token_is_in_the_real_vocabulary(accent: Accent) -> None:
    for symbol, tokens in ACCEPTED[accent].items():
        assert tokens[0] == symbol
        assert set(tokens) <= VOCABULARY.keys(), symbol


@pytest.mark.parametrize("accent", Accent)
def test_contrasts_learners_must_make_stay_separate(accent: Accent) -> None:
    accepted = ACCEPTED[accent]
    for a, b in [("ɪ", "iː"), ("ʊ", "uː"), ("æ", "ɛ"), ("θ", "s"), ("ð", "d"), ("v", "w")]:
        assert b not in accepted[a]
        assert a not in accepted[b]


def test_accents_accept_different_sounds() -> None:
    assert "ɒ" not in ACCEPTED[Accent.EN_US_GA]
    assert "ɚ" not in ACCEPTED[Accent.EN_GB_RP]


@pytest.mark.parametrize("symbol", ["", "y", "Q", "ɚ", "<pad>"])
def test_unknown_symbols_are_rejected(symbol: str) -> None:
    with pytest.raises(ValueError, match="not supported"):
        accepted_tokens(["k", symbol], Accent.EN_GB_RP, list(VOCABULARY))


def test_symbol_without_any_model_token_is_rejected() -> None:
    with pytest.raises(ValueError, match="not supported"):
        accepted_tokens(["k"], Accent.EN_GB_RP, ["<pad>", "s"])
