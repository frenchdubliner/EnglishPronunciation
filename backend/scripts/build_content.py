"""Add phonemes to the hand-written exercises: data/source.toml -> data/exercises.json.

Run from backend/ with the ML packages installed: python -m scripts.build_content
"""

import json
import re
import tomllib
from pathlib import Path
from typing import Any

from app.contracts.common import Accent
from app.modules.grading.g2p import text_to_phonemes
from app.modules.grading.phonemes import ACCEPTED

DATA = Path(__file__).resolve().parents[1] / "app" / "modules" / "content" / "data"
ACCENTS = {"rp": Accent.EN_GB_RP, "ga": Accent.EN_US_GA}
KINDS = {"sentence": "sentence", "drill": "phoneme"}  # in learning order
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

                exercises.append(
                    {
                        "accent": accent,
                        "kind": kind,
                        "level": entry["level"],
                        "text": text,
                        "words": [
                            {"text": word, "phonemes": symbols}
                            for word, symbols in zip(words, spoken, strict=True)
                        ],
                    }
                )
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
    print(f"Wrote {len(content['exercises'])} exercises and {len(content['phonemes'])} sounds")
