"""Uses mock audio arrays and synthetic log-probabilities: no model and no network."""

import io
import json
from pathlib import Path

import pytest

from app.contracts.common import Accent
from app.contracts.content import ExerciseWord
from app.contracts.ports import GradingError, GradingTarget
from app.core.config import Settings
from app.modules.grading import scoring, speech_grader
from app.modules.grading import service as service_module
from app.modules.grading.acoustic import AcousticOutput
from app.modules.grading.alignment import DtwResult, PhonemeSpan, align_phonemes, dtw
from app.modules.grading.audio import SAMPLE_RATE, load_waveform
from app.modules.grading.phonemes import accepted_tokens
from app.modules.grading.scoring import overall_score, prosody_score, score_phonemes
from app.modules.grading.service import GradingService

np = pytest.importorskip("numpy")
torch = pytest.importorskip("torch")
sf = pytest.importorskip("soundfile")
pytest.importorskip("torchaudio")

VOCABULARY = json.loads((Path(__file__).parent / "vocab.json").read_text(encoding="utf-8"))
TOKENS = tuple(sorted(VOCABULARY, key=VOCABULARY.__getitem__))
BLANK = 0
RP, GA = Accent.EN_GB_RP, Accent.EN_US_GA


def tone(seconds: float, level: float = 0.3) -> np.ndarray:
    return level * np.sin(2 * np.pi * 220 * np.arange(int(seconds * SAMPLE_RATE)) / SAMPLE_RATE)


def wav(samples: np.ndarray, rate: int = SAMPLE_RATE, subtype: str = "PCM_16") -> bytes:
    file = io.BytesIO()
    sf.write(file, samples, rate, format="WAV", subtype=subtype)
    return file.getvalue()


def frames(*tokens: str, peak: float = 0.9) -> torch.Tensor:
    """Log-probabilities with one dominant token per frame; "_" is the blank."""
    probs = torch.full((len(tokens), len(TOKENS)), (1 - peak) / (len(TOKENS) - 1))
    for i, token in enumerate(tokens):
        probs[i, BLANK if token == "_" else TOKENS.index(token)] = peak
    return probs.log()


def output(log_probs: torch.Tensor) -> AcousticOutput:
    features = torch.eye(len(log_probs), 64)
    return AcousticOutput(log_probs, features, frame_ms=20.0, tokens=TOKENS, blank=BLANK)


class FakeModel:
    version = "fake"

    def __init__(self, *tokens: str) -> None:
        self.output = output(frames(*tokens))
        self.received: list[torch.Tensor] = []

    def run(self, samples: torch.Tensor) -> AcousticOutput:
        self.received.append(samples)
        return self.output


# --- Audio ---


def test_wav_is_decoded_from_bytes_and_path(tmp_path: Path) -> None:
    data = wav(tone(0.5))
    (tmp_path / "a.wav").write_bytes(data)
    a, b = load_waveform(data), load_waveform(tmp_path / "a.wav")
    assert a.samples.dtype == torch.float32
    assert a.offset == 0 and len(a.samples) == SAMPLE_RATE // 2
    assert torch.equal(a.samples, b.samples)


def test_silence_is_trimmed_and_the_offset_kept() -> None:
    silence = np.zeros(SAMPLE_RATE)
    waveform = load_waveform(wav(np.concatenate([silence, tone(0.5), silence])))
    assert waveform.offset == pytest.approx(0.8 * SAMPLE_RATE, abs=320)
    assert len(waveform.samples) == pytest.approx(0.9 * SAMPLE_RATE, abs=640)


def test_constant_offset_is_not_speech() -> None:
    with pytest.raises(GradingError) as error:
        load_waveform(wav(np.full(SAMPLE_RATE, 0.5)))
    assert error.value.code == "no_speech"


@pytest.mark.parametrize(
    ("data", "code"),
    [
        (b"", "invalid_audio"),
        (b"not a wav file", "invalid_audio"),
        (wav(tone(1), rate=44_100), "invalid_audio"),
        (wav(np.stack([tone(1), tone(1)], axis=1)), "invalid_audio"),
        (wav(tone(1), subtype="FLOAT"), "invalid_audio"),
        (wav(np.zeros(0)), "too_short"),
        (wav(tone(0.05)), "too_short"),
        (wav(np.concatenate([np.zeros(16_000), tone(0.04), np.zeros(16_000)])), "too_short"),
        (wav(np.zeros(SAMPLE_RATE)), "no_speech"),
        (wav(tone(1, level=0.0005)), "no_speech"),
        (wav(np.clip(tone(1, level=5), -1, 1)), "clipped"),
    ],
)
def test_unusable_audio(data: bytes, code: str) -> None:
    with pytest.raises(GradingError) as error:
        load_waveform(data)
    assert error.value.code == code


def test_loud_but_undistorted_audio_is_accepted() -> None:
    load_waveform(wav(tone(1, level=0.98)))


# --- Alignment ---


def align(log_probs: torch.Tensor, *symbols: str) -> list[PhonemeSpan]:
    return align_phonemes(log_probs, accepted_tokens(symbols, GA, TOKENS), BLANK)


def test_alignment_finds_each_phoneme() -> None:
    spans = align(frames("_", "k", "_", "_", "æ", "æ", "_", "t", "_"), "k", "æ", "t")
    assert spans == [PhonemeSpan(0, 3), PhonemeSpan(3, 6), PhonemeSpan(6, 9)]


def test_a_pause_is_not_part_of_its_neighbours() -> None:
    first, second = align(frames("k", *["_"] * 50, "t"), "k", "t")
    assert first == PhonemeSpan(0, 4)
    assert second == PhonemeSpan(48, 52)


def test_repeated_phoneme_needs_a_blank() -> None:
    first, second = align(frames("t", "_", "t"), "t", "t")
    assert first.end_frame <= second.start_frame
    align(frames("t", "d"), "t", "d")
    with pytest.raises(GradingError) as error:
        align(frames("t", "t"), "t", "t")
    assert error.value.code == "too_short"


def test_fewer_frames_than_phonemes() -> None:
    with pytest.raises(GradingError) as error:
        align(frames("k", "æ"), "k", "æ", "t")
    assert error.value.code == "too_short"


def test_dtw_of_identical_features_is_the_diagonal() -> None:
    features = torch.eye(8)
    result = dtw(features, features)
    assert result.path == [(i, i) for i in range(8)]
    assert result.normalized_cost == pytest.approx(0, abs=1e-6)


def test_dtw_follows_a_slower_speaker() -> None:
    features = torch.eye(5)
    result = dtw(features.repeat_interleave(2, dim=0), features)
    assert result.path == [(i, i // 2) for i in range(10)]
    assert result.normalized_cost == pytest.approx(0, abs=1e-6)


def test_dtw_matches_a_direct_implementation() -> None:
    a, b = torch.randn(9, 4), torch.randn(6, 4)
    cost = 1 - torch.nn.functional.cosine_similarity(a[:, None], b[None], dim=2)
    total = np.full((10, 7), np.inf)
    total[0, 0] = 0
    for i in range(1, 10):
        for j in range(1, 7):
            before = min(total[i - 1, j], total[i, j - 1], total[i - 1, j - 1])
            total[i, j] = float(cost[i - 1, j - 1]) + before
    result = dtw(a, b)
    assert result.path[0] == (0, 0) and result.path[-1] == (8, 5)
    assert result.normalized_cost * len(result.path) == pytest.approx(total[9, 6], abs=1e-4)


# --- Scoring ---


def score(log_probs: torch.Tensor, *symbols: str, accent: Accent = GA, offset_ms: float = 0):
    accepted = accepted_tokens(symbols, accent, TOKENS)
    spans = align_phonemes(log_probs, accepted, BLANK)
    return score_phonemes(output(log_probs), symbols, accepted, spans, offset_ms)


def test_correct_substituted_and_missing_phonemes() -> None:
    spoken = frames("_", "s", "_", "ɪ", "_", "_", "_", "_", "_", peak=0.95)
    theta, vowel, missing = score(spoken, "θ", "ɪ", "k")
    assert (theta.heard, vowel.heard, missing.heard) == ("s", "ɪ", None)
    assert vowel.score > 95
    assert theta.score == missing.score == 0


def test_score_rises_with_probability() -> None:
    scores = [score(frames("_", "s", "_", peak=p), "s")[0].score for p in (0.1, 0.3, 0.6, 0.99)]
    assert scores == sorted(scores) and len(set(scores)) == 4
    assert all(0 <= s <= 100 for s in scores)


def test_accent_decides_which_vowel_is_right() -> None:
    american_bath = frames("b", "_", "æ", "_", "θ")
    assert score(american_bath, "b", "æ", "θ", accent=GA)[1].score > 95
    assert score(american_bath, "b", "ɑː", "θ", accent=RP)[1].score == 0


def test_equivalent_token_counts_as_the_expected_phoneme() -> None:
    [goat] = score(frames("_", "oʊ", "_"), "əʊ", accent=RP)
    assert goat.heard == goat.expected == "əʊ"
    assert goat.score > 95


def test_heard_is_never_a_tone_marker() -> None:
    log_probs = frames("_", "a5", "_", peak=0.6)
    log_probs[1, TOKENS.index("ɑː")] = np.log(0.2)
    assert score(log_probs, "s")[0].heard == "ɑː"


def test_timestamps_include_the_offset() -> None:
    [phoneme] = score(frames(*["_"] * 10, "s", *["_"] * 10), "s", offset_ms=800)
    assert (phoneme.start_ms, phoneme.end_ms) == (800 + 7 * 20, 800 + 14 * 20)


def test_prosody() -> None:
    even = [(2 * i, i) for i in range(50)]
    uneven = [(i, 0) for i in range(50)] + [(50 + i, i) for i in range(50)]
    assert prosody_score(DtwResult(even, 0.1)) == 100
    assert prosody_score(DtwResult(uneven, 0.1)) < 20
    assert prosody_score(DtwResult(even, 0.6)) == 0
    assert prosody_score(DtwResult([(0, 0)], 0.1)) == 100
    assert overall_score(80, None) == 80
    assert 80 < overall_score(80, 100) < 100


# --- Public function and service ---


def test_grade_speech_payload(monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.setattr(speech_grader, "text_to_phonemes", lambda *_: [["w", "ɔː"], ["k"]])
    model = FakeModel("_", "w", "_", "ɔː", "_", "t", "_")
    result = speech_grader.grade_speech(wav(tone(0.5)), "walk", "RP", model)

    assert list(result) == ["overall_score", "phonemes"]
    assert [list(p) for p in result["phonemes"]] == [["phoneme", "score", "start_ms", "end_ms"]] * 3
    assert [p["phoneme"] for p in result["phonemes"]] == ["w", "ɔː", "k"]
    assert all(type(p["start_ms"]) is int and type(p["end_ms"]) is int for p in result["phonemes"])
    assert all(p["start_ms"] < p["end_ms"] for p in result["phonemes"])
    assert result["phonemes"][2]["score"] == 0
    assert result["overall_score"] == pytest.approx(
        sum(p["score"] for p in result["phonemes"]) / 3, abs=0.1
    )
    assert json.loads(json.dumps(result)) == result


def test_unknown_accent() -> None:
    with pytest.raises(ValueError, match="accent"):
        speech_grader.grade_speech(wav(tone(0.5)), "walk", "en-GB", FakeModel("_"))  # type: ignore[arg-type]


def test_recording_without_recognised_speech() -> None:
    with pytest.raises(GradingError) as error:
        speech_grader.evaluate(FakeModel("_", "_", "_"), wav(tone(0.5)), ["k"], GA)
    assert error.value.code == "no_speech"


@pytest.fixture
def grade(tmp_path: Path, monkeypatch: pytest.MonkeyPatch):
    recording = tmp_path / "recording.wav"
    recording.write_bytes(wav(tone(0.5)))
    model = FakeModel("_", "k", "_", "æ", "_", "t", "_", "s", "_")
    monkeypatch.setattr(service_module, "get_model", lambda *_: model)

    def run(reference: Path | None):
        words = (
            ExerciseWord(text="cat", phonemes=["k", "æ", "t"]),
            ExerciseWord(text="is", phonemes=["s"]),
        )
        target = GradingTarget(accent=GA, words=words, reference_audio=reference)
        return GradingService(Settings()).grade(recording, target)

    return run


def test_service_uses_the_target_phonemes(grade) -> None:
    result = grade(None)
    assert [(p.word_index, p.phoneme_index, p.expected) for p in result.phonemes] == [
        (0, 0, "k"),
        (0, 1, "æ"),
        (0, 2, "t"),
        (1, 0, "s"),
    ]
    assert result.prosody is None
    assert result.overall == result.pronunciation > 90
    assert result.model_version.startswith("fake+scoring.")


def test_service_compares_with_the_reference(grade, tmp_path: Path, monkeypatch) -> None:
    reference = tmp_path / "reference.wav"
    reference.write_bytes(wav(tone(0.5)))
    assert grade(reference).prosody is None, "switched off"
    monkeypatch.setattr(scoring, "SCORE_PROSODY", True)
    assert grade(reference).prosody == 100


@pytest.mark.parametrize("content", [None, b"broken"])
def test_bad_reference_does_not_fail_the_learner(
    grade, tmp_path: Path, monkeypatch, content
) -> None:
    monkeypatch.setattr(scoring, "SCORE_PROSODY", True)
    reference = tmp_path / "reference.wav"
    if content is not None:
        reference.write_bytes(content)
    result = grade(reference)
    assert result.prosody is None
    assert result.overall == result.pronunciation
