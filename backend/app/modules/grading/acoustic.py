"""Stage 2: Wav2Vec2 phoneme recognition."""

from __future__ import annotations

import json
from dataclasses import dataclass
from functools import lru_cache
from pathlib import Path
from threading import Lock
from typing import TYPE_CHECKING, Any

if TYPE_CHECKING:
    import torch

# Weights are fixed per model, because scores are only comparable within one version.
REVISIONS = {"facebook/wav2vec2-lv-60-espeak-cv-ft": "ae45363bf3413b374fecd9dc8bc1df0e24c3b7f4"}

# Middle layers describe the sound more than the speaker, which suits DTW between two people.
FEATURE_LAYER = 10


@dataclass(frozen=True, slots=True)
class AcousticOutput:
    log_probs: torch.Tensor  # (frames, vocab), log-softmax over phoneme tokens
    features: torch.Tensor  # (frames, dim), hidden states used for DTW
    frame_ms: float
    tokens: tuple[str, ...]  # token text by id
    blank: int


class AcousticModel:
    def __init__(self, model_name: str, device: str) -> None:
        """Keep this cheap; load the weights on first use so the API starts without them."""
        self.model_name = model_name
        self.device = device
        self._lock = Lock()
        self._loaded: tuple[Any, Any, tuple[str, ...]] | None = None

    @property
    def version(self) -> str:
        revision = REVISIONS.get(self.model_name)
        return f"{self.model_name}@{revision[:8]}" if revision else self.model_name

    def _load(self) -> tuple[Any, Any, tuple[str, ...]]:
        with self._lock:
            if self._loaded is None:
                from huggingface_hub import snapshot_download
                from transformers import AutoFeatureExtractor, Wav2Vec2ForCTC

                # Load from a local folder: given a name, transformers would also download a
                # converted copy of the weights in the background.
                folder = Path(self.model_name)
                if not folder.is_dir():
                    folder = Path(
                        snapshot_download(
                            self.model_name,
                            revision=REVISIONS.get(self.model_name),
                            allow_patterns=["*.json", "*.safetensors", "pytorch_model*.bin"],
                        )
                    )
                # The vocabulary is read directly: the tokenizer class needs a system eSpeak.
                vocab: dict[str, int] = json.loads((folder / "vocab.json").read_text("utf-8"))
                extractor = AutoFeatureExtractor.from_pretrained(folder)
                model = Wav2Vec2ForCTC.from_pretrained(folder)
                self._loaded = (
                    model.to(self.device).eval(),
                    extractor,
                    tuple(sorted(vocab, key=vocab.__getitem__)),
                )
            return self._loaded

    def run(self, samples: torch.Tensor) -> AcousticOutput:
        """`samples` is mono audio at audio.SAMPLE_RATE."""
        import torch

        from app.modules.grading.audio import SAMPLE_RATE

        model, extractor, tokens = self._load()
        inputs = extractor(samples.numpy(), sampling_rate=SAMPLE_RATE, return_tensors="pt")
        with torch.inference_mode():
            output = model(inputs.input_values.to(self.device), output_hidden_states=True)
            return AcousticOutput(
                log_probs=output.logits[0].float().log_softmax(-1).cpu(),
                features=output.hidden_states[FEATURE_LAYER][0].float().cpu(),
                frame_ms=1000 * model.config.inputs_to_logits_ratio / SAMPLE_RATE,
                tokens=tokens,
                blank=model.config.pad_token_id,
            )


@lru_cache
def get_model(model_name: str, device: str) -> AcousticModel:
    """One instance per process: the weights take more than a gigabyte."""
    return AcousticModel(model_name, device)
