"""Grade a recording against a text: the stages of this folder behind one function."""

from __future__ import annotations

from collections.abc import Sequence
from dataclasses import dataclass
from pathlib import Path
from typing import Literal, TypedDict

from app.contracts.common import Accent
from app.contracts.ports import GradingError
from app.core.config import get_settings
from app.modules.grading.acoustic import AcousticModel, AcousticOutput, get_model
from app.modules.grading.alignment import align_phonemes
from app.modules.grading.audio import SAMPLE_RATE, load_waveform
from app.modules.grading.g2p import text_to_phonemes
from app.modules.grading.phonemes import accepted_tokens
from app.modules.grading.scoring import ScoredPhoneme, pronunciation_score, score_phonemes

ACCENTS = {"RP": Accent.EN_GB_RP, "GA": Accent.EN_US_GA}


class PhonemePayload(TypedDict):
    phoneme: str
    score: float
    start_ms: int
    end_ms: int


class SpeechGrade(TypedDict):
    overall_score: float
    phonemes: list[PhonemePayload]


@dataclass(frozen=True, slots=True)
class Evaluation:
    phonemes: list[ScoredPhoneme]
    output: AcousticOutput


def grade_speech(
    audio: Path | bytes,
    text: str,
    accent: Literal["RP", "GA"],
    model: AcousticModel | None = None,
) -> SpeechGrade:
    """Grade 16 kHz mono PCM WAV audio. The result can be serialised to JSON as it is.

    Raise GradingError if the audio cannot be graded, and ValueError for an unknown accent or a
    text that cannot be pronounced.
    """
    if accent not in ACCENTS:
        raise ValueError(f"Unknown accent {accent!r}; expected 'RP' or 'GA'")
    target = ACCENTS[accent]
    symbols = [symbol for word in text_to_phonemes(text, target) for symbol in word]
    if model is None:
        settings = get_settings()
        model = get_model(settings.acoustic_model, settings.torch_device)

    phonemes = evaluate(model, audio, symbols, target).phonemes
    return {
        "overall_score": pronunciation_score(phonemes),
        "phonemes": [
            {
                "phoneme": p.expected,
                "score": p.score,
                "start_ms": p.start_ms,
                "end_ms": p.end_ms,
            }
            for p in phonemes
        ],
    }


def evaluate(
    model: AcousticModel, audio: Path | bytes, symbols: Sequence[str], accent: Accent
) -> Evaluation:
    """Score each expected phoneme. Raises like grade_speech."""
    waveform = load_waveform(audio)
    output = model.run(waveform.samples)
    accepted = accepted_tokens(symbols, accent, output.tokens)
    if bool((output.log_probs.argmax(dim=1) == output.blank).all()):
        raise GradingError("no_speech", "No speech was recognised in the recording")
    spans = align_phonemes(output.log_probs, accepted, output.blank)
    offset_ms = 1000 * waveform.offset / SAMPLE_RATE
    return Evaluation(score_phonemes(output, symbols, accepted, spans, offset_ms), output)
