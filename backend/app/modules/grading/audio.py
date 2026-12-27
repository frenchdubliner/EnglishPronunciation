"""Stage 1: decode and check the recording."""

from __future__ import annotations

import io
from dataclasses import dataclass
from pathlib import Path
from typing import TYPE_CHECKING

from app.contracts.ports import GradingError

if TYPE_CHECKING:
    import torch

SAMPLE_RATE = 16_000

WINDOW = SAMPLE_RATE // 50  # 20 ms, for measuring loudness
MIN_SPEECH_SECONDS = 0.1
SILENCE_RMS = 10 ** (-55 / 20)  # quieter than this everywhere: nobody spoke
TRIM_BELOW_PEAK = 10 ** (-40 / 20)  # relative to the loudest window
TRIM_PADDING = SAMPLE_RATE // 5  # keeps soft consonants at the edges
CLIP_LEVEL = 0.99  # of the largest sample
MAX_CLIPPED = 0.2  # share of the speech samples; the model copes well with less


@dataclass(frozen=True, slots=True)
class Waveform:
    samples: torch.Tensor  # (samples,), mono float32 at SAMPLE_RATE, silence trimmed
    offset: int  # samples removed from the start of the recording


def load_waveform(source: Path | bytes) -> Waveform:
    """Decode a 16 kHz mono PCM WAV file, given as a path or as its content.

    Raise GradingError("invalid_audio" | "too_short" | "no_speech" | "clipped").
    """
    import soundfile

    data = source if isinstance(source, bytes) else source.read_bytes()
    try:
        with soundfile.SoundFile(io.BytesIO(data)) as f:
            if f.format not in ("WAV", "WAVEX") or not f.subtype.startswith("PCM_"):
                raise GradingError("invalid_audio", f"Expected PCM WAV, got {f.format} {f.subtype}")
            if f.samplerate != SAMPLE_RATE:
                raise GradingError("invalid_audio", f"Expected 16000 Hz, got {f.samplerate}")
            if f.channels != 1:
                raise GradingError("invalid_audio", f"Expected mono, got {f.channels} channels")
            samples = f.read(dtype="float32")
    except soundfile.LibsndfileError as exc:
        raise GradingError("invalid_audio", "The recording is not a readable WAV file") from exc
    return prepare(samples)


def prepare(samples: object) -> Waveform:
    """Check and trim mono samples in [-1, 1] at SAMPLE_RATE. Raises like load_waveform."""
    import torch

    signal = torch.as_tensor(samples, dtype=torch.float32)
    if signal.ndim != 1 or not torch.isfinite(signal).all():
        raise GradingError("invalid_audio", "Expected finite mono samples")
    if len(signal) < MIN_SPEECH_SECONDS * SAMPLE_RATE:
        raise GradingError("too_short", "The recording is too short")

    clipped = signal.abs() >= CLIP_LEVEL  # before removing the offset, which moves the limit
    signal = signal - signal.mean()

    usable = len(signal) // WINDOW * WINDOW
    loudness = signal[:usable].view(-1, WINDOW).square().mean(dim=1).sqrt()
    peak = float(loudness.max())
    if peak < SILENCE_RMS:
        raise GradingError("no_speech", "The recording is silent")

    loud = (loudness > peak * TRIM_BELOW_PEAK).nonzero().flatten()
    first, last = int(loud[0]) * WINDOW, (int(loud[-1]) + 1) * WINDOW
    if last - first < MIN_SPEECH_SECONDS * SAMPLE_RATE:
        raise GradingError("too_short", "The recording contains too little speech")
    if float(clipped[first:last].float().mean()) > MAX_CLIPPED:
        raise GradingError("clipped", "The recording is distorted; the microphone is too loud")

    start = max(0, first - TRIM_PADDING)
    return Waveform(signal[start : last + TRIM_PADDING].contiguous(), start)
