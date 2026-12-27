"""Stage 4: turn alignments into 0-100 scores.

The constants are UNCALIBRATED. They were chosen on a few minutes of native recordings, where
they separate the spoken phoneme from a similar wrong one. They have not been compared with
human ratings of learners.
"""

from __future__ import annotations

import math
import re
from collections.abc import Sequence
from dataclasses import dataclass

from app.modules.grading.acoustic import AcousticOutput
from app.modules.grading.alignment import DtwResult, PhonemeSpan

# Change this with anything that changes scores: they are only comparable within one version.
SCORING_VERSION = "1"

ZERO_PROBABILITY = 0.02  # scores 0; a probability of 1 scores 100, on a logarithmic scale

# Off, because it is unfair to correct speech: measured against one British speaker, sentences read
# by other British speakers scored 73 on average and as low as 20 (American ones 97 and 76).
SCORE_PROSODY = False
PROSODY_WEIGHT = 0.15
# Mean distance between the two timelines, as a share of the length.
GOOD_TIMING, BAD_TIMING = 0.03, 0.15
# DTW cost. Two natives saying the same text cost under 0.2; different texts, about 0.5.
SAME_TEXT, OTHER_TEXT = 0.25, 0.5

# The vocabulary covers many languages. Tone digits and the like are not IPA, so not shown.
_NOT_IPA = re.compile(r"[<\d.:?\"^\[A-Z]")


@dataclass(frozen=True, slots=True)
class ScoredPhoneme:
    expected: str
    heard: str | None  # most likely phoneme; None if nothing was pronounced
    score: float
    start_ms: int
    end_ms: int


def score_phonemes(
    output: AcousticOutput,
    symbols: Sequence[str],
    accepted: Sequence[tuple[int, ...]],
    spans: Sequence[PhonemeSpan],
    offset_ms: float,
) -> list[ScoredPhoneme]:
    """`offset_ms` is the position of the first frame in the original recording."""
    probs = output.log_probs.exp()
    ipa = [i for i, t in enumerate(output.tokens) if i != output.blank and not _NOT_IPA.search(t)]
    result = []
    for symbol, ids, span in zip(symbols, accepted, spans, strict=True):
        frames = probs[span.start_frame : span.end_frame]
        probability = float(frames[:, list(ids)].sum(dim=1).max())

        clearest = frames[int(frames[:, output.blank].argmin())]
        token = ipa[int(clearest[ipa].argmax())]
        if clearest[output.blank] > 0.5:
            heard = None
        else:
            heard = symbol if token in ids else output.tokens[token]

        result.append(
            ScoredPhoneme(
                expected=symbol,
                heard=heard,
                score=_probability_score(probability),
                start_ms=round(offset_ms + span.start_frame * output.frame_ms),
                end_ms=round(offset_ms + span.end_frame * output.frame_ms),
            )
        )
    return result


def pronunciation_score(phonemes: Sequence[ScoredPhoneme]) -> float:
    return round(sum(p.score for p in phonemes) / len(phonemes), 1)


def prosody_score(result: DtwResult) -> float:
    """Rhythm compared with the reference: how evenly the two recordings progress.

    Speaking slower or faster throughout costs nothing. Pitch is not measured. If the words
    differ, the timelines cannot be compared and the score drops to 0.
    """
    learner_end, reference_end = (max(1, last) for last in result.path[-1])
    deviation = sum(abs(i / learner_end - j / reference_end) for i, j in result.path)
    timing = _falling(deviation / len(result.path), GOOD_TIMING, BAD_TIMING)
    return round(100 * timing * _falling(result.normalized_cost, SAME_TEXT, OTHER_TEXT), 1)


def overall_score(pronunciation: float, prosody: float | None) -> float:
    if prosody is None:
        return pronunciation
    return round((1 - PROSODY_WEIGHT) * pronunciation + PROSODY_WEIGHT * prosody, 1)


def _probability_score(probability: float) -> float:
    if probability <= ZERO_PROBABILITY:
        return 0.0
    return round(min(100.0, 100 * (1 - math.log(probability) / math.log(ZERO_PROBABILITY))), 1)


def _falling(value: float, best: float, worst: float) -> float:
    """1 up to `best`, then linearly down to 0 at `worst`."""
    return min(1.0, max(0.0, (worst - value) / (worst - best)))
