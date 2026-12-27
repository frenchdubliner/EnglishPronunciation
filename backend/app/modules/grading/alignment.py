"""Stage 3: locate the expected phonemes, and compare timing with the reference."""

from __future__ import annotations

from collections.abc import Sequence
from dataclasses import dataclass
from typing import TYPE_CHECKING

from app.contracts.ports import GradingError

if TYPE_CHECKING:
    import torch

MAX_EXTENSION = 3  # frames


@dataclass(frozen=True, slots=True)
class PhonemeSpan:
    start_frame: int
    end_frame: int  # exclusive


@dataclass(frozen=True, slots=True)
class DtwResult:
    path: list[tuple[int, int]]  # (learner frame, reference frame)
    normalized_cost: float


def align_phonemes(
    log_probs: torch.Tensor, accepted: Sequence[tuple[int, ...]], blank: int
) -> list[PhonemeSpan]:
    """CTC forced alignment; one span per phoneme, in order and without overlap.

    `accepted` holds, for each expected phoneme, the token ids that count as that phoneme.
    Raise GradingError("too_short") if the recording has too few frames.
    """
    import torch
    from torchaudio.functional import forced_align, merge_tokens

    if not accepted:
        raise ValueError("No phonemes to align")
    repeats = sum(a == b for a, b in zip(accepted, accepted[1:], strict=False))
    if len(log_probs) < len(accepted) + repeats:  # CTC needs a blank between equal phonemes
        raise GradingError("too_short", "The recording is too short for the expected text")

    # One column per distinct phoneme, after the blank.
    columns = {tokens: i for i, tokens in enumerate(dict.fromkeys(accepted), start=1)}
    emission = torch.stack(
        [log_probs[:, blank], *(log_probs[:, list(t)].logsumexp(dim=1) for t in columns)], dim=1
    )
    targets = torch.tensor([[columns[tokens] for tokens in accepted]])
    path, scores = forced_align(emission[None], targets, blank=0)
    peaks = merge_tokens(path[0], scores[0], blank=0)
    return _extend([(p.start, p.end) for p in peaks], len(log_probs))


def _extend(peaks: list[tuple[int, int]], frames: int) -> list[PhonemeSpan]:
    """CTC marks a phoneme with a peak of a frame or two. Share the blanks between neighbours.

    The extension is limited, so a pause does not become part of the phonemes around it.
    """
    spans = []
    for i, (start, end) in enumerate(peaks):
        before = peaks[i - 1][1] if i else 0
        after = peaks[i + 1][0] if i + 1 < len(peaks) else frames
        spans.append(
            PhonemeSpan(
                max(start - MAX_EXTENSION, before if i == 0 else (before + start) // 2),
                min(end + MAX_EXTENSION, after if i + 1 == len(peaks) else (end + after) // 2),
            )
        )
    return spans


def dtw(learner: torch.Tensor, reference: torch.Tensor) -> DtwResult:
    """Dynamic time warping over (frames, dim) features, with cosine distance."""
    import numpy as np
    from torch.nn.functional import normalize

    distance = (1 - normalize(learner, dim=1) @ normalize(reference, dim=1).T).double().numpy()
    rows, cols = distance.shape
    # Fill by anti-diagonal: its cells only depend on the two diagonals before it.
    total = np.full((rows + 1, cols + 1), np.inf)
    total[0, 0] = 0
    for diagonal in range(2, rows + cols + 1):
        i = np.arange(max(1, diagonal - cols), min(rows, diagonal - 1) + 1)
        j = diagonal - i
        best = np.minimum(np.minimum(total[i - 1, j], total[i, j - 1]), total[i - 1, j - 1])
        total[i, j] = distance[i - 1, j - 1] + best

    i, j = rows, cols
    path = [(i - 1, j - 1)]
    while (i, j) != (1, 1):
        steps = ((i - 1, j - 1), (i - 1, j), (i, j - 1))
        i, j = min(steps, key=lambda step: total[step])
        path.append((i - 1, j - 1))
    path.reverse()
    return DtwResult(path, float(total[rows, cols]) / len(path))
