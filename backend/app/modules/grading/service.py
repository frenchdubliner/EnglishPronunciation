import logging
from pathlib import Path

from app.contracts.ports import GradingError, GradingTarget
from app.contracts.practice import GradeResult, PhonemeScore
from app.core.config import Settings
from app.modules.grading import scoring
from app.modules.grading.acoustic import AcousticOutput, get_model
from app.modules.grading.alignment import dtw
from app.modules.grading.audio import load_waveform
from app.modules.grading.scoring import (
    SCORING_VERSION,
    overall_score,
    pronunciation_score,
    prosody_score,
)
from app.modules.grading.speech_grader import evaluate

logger = logging.getLogger(__name__)


class GradingService:
    """Implements GradingPort."""

    def __init__(self, settings: Settings) -> None:
        self._model = get_model(settings.acoustic_model, settings.torch_device)

    def prepare(self) -> None:
        self._model.load()

    def grade(self, recording: Path, target: GradingTarget) -> GradeResult:
        positions = [
            (w, p) for w, word in enumerate(target.words) for p in range(len(word.phonemes))
        ]
        symbols = [target.words[w].phonemes[p] for w, p in positions]
        evaluation = evaluate(self._model, recording, symbols, target.accent)

        pronunciation = pronunciation_score(evaluation.phonemes)
        prosody = self._prosody(evaluation.output, target.reference_audio)
        return GradeResult(
            overall=overall_score(pronunciation, prosody),
            pronunciation=pronunciation,
            prosody=prosody,
            phonemes=[
                PhonemeScore(
                    word_index=word_index,
                    phoneme_index=phoneme_index,
                    expected=p.expected,
                    heard=p.heard,
                    score=p.score,
                    start_ms=p.start_ms,
                    end_ms=p.end_ms,
                )
                for (word_index, phoneme_index), p in zip(
                    positions, evaluation.phonemes, strict=True
                )
            ],
            model_version=f"{self._model.version}+scoring.{SCORING_VERSION}",
        )

    def _prosody(self, learner: AcousticOutput, reference_audio: Path | None) -> float | None:
        if reference_audio is None or not scoring.SCORE_PROSODY:
            return None
        try:
            reference = self._model.run(load_waveform(reference_audio).samples)
        except (GradingError, OSError):
            # Not the learner's fault, so do not report their recording as unusable.
            logger.exception("Unusable reference audio: %s", reference_audio)
            return None
        return prosody_score(dtw(learner.features, reference.features))
