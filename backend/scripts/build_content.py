"""Add phonemes and human recordings to the exercises.

data/source.toml -> data/exercises.json and data/audio/. Each recording is checked by the grader,
which also locates its words.

Run from backend/ with the ML packages installed: python -m scripts.build_content
"""

import json
import re
import tomllib
from pathlib import Path
from typing import Any

from app.contracts.common import Accent
from app.core.config import get_settings
from app.modules.grading.acoustic import get_model
from app.modules.grading.g2p import text_to_phonemes
from app.modules.grading.phonemes import ACCEPTED
from app.modules.grading.scoring import pronunciation_score
from app.modules.grading.speech_grader import evaluate
from scripts.recordings import fetch

DATA = Path(__file__).resolve().parents[1] / "app" / "modules" / "content" / "data"
ACCENTS = {"rp": Accent.EN_GB_RP, "ga": Accent.EN_US_GA}
AUDIO = DATA / "audio"
KINDS = {"sentence": "sentence", "drill": "phoneme"}  # in learning order
MIN_SCORE = 88  # a lower score means a wrong sentence, a bad recording or an unusual reading
WORD = re.compile(r"[^\W\d_]+(?:['’][^\W\d_]+)*")


def split_words(words: list[str], groups: list[list[str]], accent: Accent) -> list[list[str]]:
    """Give each written word its phonemes.

    eSpeak joins unstressed words ("on the" is one group), so joined groups are cut where the
    parts look most like the words spoken on their own.
    """
    alone = [[s for g in text_to_phonemes(word, accent) for s in g] for word in words]
    sounds = [s for group in groups for s in group]
    ends = set()  # every group ends with a word
    for group in groups:
        ends.add(len(group) + max(ends, default=0))

    # best[n] = (cost, cuts) for the first i words covering the first n sounds
    best: dict[int, tuple[int, list[int]]] = {0: (0, [])}
    for word in alone:
        following: dict[int, tuple[int, list[int]]] = {}
        for start, (cost, cuts) in best.items():
            for end in range(start + 1, len(sounds) + 1):
                total = cost + distance(sounds[start:end], word)
                if end not in following or total < following[end][0]:
                    following[end] = (total, [*cuts, end])
                if end in ends:
                    break  # a word cannot continue into the next group
        best = following
    if len(sounds) not in best:
        raise ValueError(f"cannot match {words} to {groups}")
    cuts = [0, *best[len(sounds)][1]]
    return [sounds[a:b] for a, b in zip(cuts, cuts[1:], strict=False)]


def distance(a: list[str], b: list[str]) -> int:
    row = list(range(len(b) + 1))
    for i, x in enumerate(a, 1):
        previous, row[0] = row[0], i
        for j, y in enumerate(b, 1):
            previous, row[j] = row[j], min(row[j] + 1, row[j - 1] + 1, previous + (x != y))
    return row[-1]


def record(source: dict[str, str], key: str, spoken: list[list[str]], accent: Accent):
    """Fetch a recording if needed. Return its file name, the span of each word, and its score."""
    corpus, speaker = source["corpus"], source["speaker"]
    path = AUDIO / f"{corpus}-{speaker}-{key}.wav"
    if not path.exists():
        path.write_bytes(fetch(corpus, speaker, key))

    settings = get_settings()
    model = get_model(settings.acoustic_model, settings.torch_device)
    phonemes = evaluate(model, path, [s for word in spoken for s in word], accent).phonemes
    spans, first = [], 0
    for word in spoken:
        last = first + len(word) - 1
        spans.append({"start_ms": phonemes[first].start_ms, "end_ms": phonemes[last].end_ms})
        first = last + 1
    return path.name, spans, pronunciation_score(phonemes)


def build() -> dict[str, Any]:
    source = tomllib.loads((DATA / "source.toml").read_text("utf-8"))
    exercises, phonemes, problems = [], [], []
    for name, accent in ACCENTS.items():
        for section, kind in KINDS.items():
            for entry in source[section]:
                if name not in entry.get("accents", ACCENTS):
                    continue
                text = entry["text"]
                words = WORD.findall(text)
                spoken = split_words(words, text_to_phonemes(text, accent), accent)

                unknown = {s for w in spoken for s in w} - set(ACCEPTED[accent])
                if unknown:
                    problems.append(f"{name} {text!r}: the grader does not know {unknown}")
                if section == "drill":
                    sound = entry["sound"]
                    sound = sound[name] if isinstance(sound, dict) else sound
                    for word, symbols in zip(words, spoken, strict=True):
                        if sound not in symbols:
                            problems.append(f"{name} {word!r} has no /{sound}/: {symbols}")
                    phonemes.append({"accent": accent, "symbol": sound, "example_word": words[0]})

                exercise = {
                    "accent": accent,
                    "kind": kind,
                    "level": entry["level"],
                    "text": text,
                    "words": [
                        {"text": word, "phonemes": symbols}
                        for word, symbols in zip(words, spoken, strict=True)
                    ],
                }
                if "recording" in entry:
                    file, spans, score = record(
                        source["speakers"][name], entry["recording"], spoken, accent
                    )
                    if score < MIN_SCORE:
                        problems.append(f"{name} {text!r}: the recording scores only {score}")
                    exercise["reference_audio_path"] = file
                    for word, span in zip(exercise["words"], spans, strict=True):
                        word["reference_span"] = span
                exercises.append(exercise)
    if problems:
        raise SystemExit("\n".join(problems))
    return {"phonemes": phonemes, "exercises": exercises}


if __name__ == "__main__":
    content = build()
    lines = [
        f'  "{key}": [\n'
        + ",\n".join("    " + json.dumps(row, ensure_ascii=False) for row in rows)
        + "\n  ]"
        for key, rows in content.items()
    ]
    (DATA / "exercises.json").write_text("{\n" + ",\n".join(lines) + "\n}\n", encoding="utf-8")
    used = {row.get("reference_audio_path") for row in content["exercises"]}
    for path in AUDIO.glob("*.wav"):
        if path.name not in used:
            path.unlink()
    print(f"Wrote {len(content['exercises'])} exercises and {len(content['phonemes'])} sounds")
