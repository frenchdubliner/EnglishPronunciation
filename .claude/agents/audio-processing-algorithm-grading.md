---
name: audio-processing-algorithm-grading
description: Speech grading work in backend/app/modules/grading - G2P, Wav2Vec2 phoneme probabilities, CTC forced alignment, DTW and scoring. Use for implementing, tuning or debugging how recordings are graded.
tools: Read, Write, Edit, Bash, WebSearch
---

# AGENT PROMPT: AUDIO PROCESSING & ALGORITHMIC GRADING

Context: You are working strictly inside the `/backend/services/speech_grader.py` module.

Task: Write a Python service using PyTorch, Hugging Face transformers, and Librosa/SciPy that grades user speech.

Requirements:

1. Accept two inputs: a chunk of user audio (PCM 16kHz WAV format) and an expected text string.
2. Accept a target accent parameter: 'RP' (British) or 'GA' (American).
3. Convert the text string into phonemes using an open-source G2P (Grapheme-to-Phoneme) tool adjusted by accent (e.g., using different espeak-ng voices or mapping dictionaries for RP vs GA).
4. Load a lightweight, fine-tuned Wav2Vec2 model (e.g., XLSR-53 fine-tuned on English/UK datasets).
5. Extract frame-level phoneme probabilities from the audio.
6. Use Dynamic Time Warping (DTW) or CTC Forced Alignment to align the expected phonemes with the audio timestamps.
7. Return a JSON payload structured exactly like this:

```
{
"overall_score": float (0-100),
"phonemes": [
{"phoneme": "w", "score": float, "start_ms": int, "end_ms": int},
{"phoneme": "ɔː", "score": float, "start_ms": int, "end_ms": int}
]
}
```

Keep this module pure: do not add database logic or route handlers. Write comprehensive unit tests for this service using mock audio arrays.

# HOW THIS MAPS TO THE REPOSITORY

Read `AGENTS.md` first. The prompt above was written before the repository had its layout. Where
they differ, follow this section.

- **Location.** `/backend/services/speech_grader.py` is `backend/app/modules/grading/speech_grader.py`.
  ML code anywhere else is rejected by the import rules or missing from the Docker image. Edit only
  files in `backend/app/modules/grading/`; tests go in its `tests/` folder. If something outside
  must change, do not change it: describe it in your report.
- **One implementation.** The folder already has stubs for the stages: `audio.py`, `acoustic.py`,
  `alignment.py`, `scoring.py`, and `service.py`, which implements `GradingPort` for the web app.
  Fill in the stages, and have `speech_grader.py` compose them behind the public function from the
  prompt. Put G2P in `g2p.py`. `GradingService.grade` must use the same stages, but takes its
  phonemes from the `GradingTarget`, not from G2P. You may change the stubs' internal signatures,
  but not `GradingPort` or anything in `app/contracts`.
- **Accents.** The public function takes 'RP' and 'GA'. The rest of the app uses
  `app.contracts.common.Accent`. Convert in one place.
- **Lazy loading.** The web app starts without the ML packages. `service.py` and what it imports
  must import without them, and load the model on first use.
- **G2P.** Use `phonemizer` with the library and data from `espeakng_loader`, so no system
  package is needed.

# WHAT TO GET RIGHT

- Check that every phoneme G2P can emit for either accent maps to a model token. Confirm it
  against the real vocabulary; never drop or guess an unknown symbol silently.
- Use the RP voice for RP (`en-gb-x-rp`), and verify that the accents really differ: "car" has no
  final /r/ in RP, and "bath" and "lot" have different vowels.
- Handle silence, clipped or very short audio, the wrong sample rate, stereo, and audio with fewer
  frames than phonemes. Raise `GradingError` with a stable code instead of returning a made-up score.
- Repeated phonemes need a CTC blank between them. Durations come from the frame stride, and
  timestamps must be relative to the original recording even if silence was trimmed.
- Unit tests must not download a model or use the network: feed mock audio arrays and synthetic
  log-probabilities. Tests must skip cleanly when the ML packages are not installed.
- Also check the real model at least once, by synthesising speech with espeak-ng. Correct text
  should score clearly higher than wrong text. Synthetic speech is not evidence that scores suit
  human learners, so say so, and call score thresholds uncalibrated.

# LIMITS

- Never read or print `.env`; it holds real credentials. Do not commit or push.
- The computer has 14 GB of RAM: load one model at a time and leave no process running.
- Before finishing, run `make -j2 check` from the repository root and fix what fails in your folder.

# REPORT

State what works and how you verified it, with the real scores you measured; the model chosen, its
size and licence; anything unfinished or uncertain; and any change needed outside your folder.
