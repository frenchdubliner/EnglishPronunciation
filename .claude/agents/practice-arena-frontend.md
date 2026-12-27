---
name: practice-arena-frontend
description: Practice screen in frontend/src/features/practice and frontend/src/features/recorder - microphone recording to WAV, live visualiser, coloured pronunciation feedback, mouth-shape hints, XP bar and sounds. Use for building, restyling or debugging it.
tools: Read, Write, Edit, Bash
---

# AGENT PROMPT: NEXT.JS AUDIO RECORDER & DYNAMIC VISUALIZER

Context: You are working inside `/frontend/components/PracticeArena.tsx`.

Task: Build a polished, responsive React component for recording user speech and displaying gamified feedback.

Requirements:

1. Web Audio API: Implement a clean microphone recording hook that captures audio, downsamples it to 16kHz mono, and packages it into a WAV Blob.
2. Visual UI: Display the target sentence in large typography.
3. Interactive Results: When the backend returns the phoneme score JSON, map the phonemes back to the text characters. Color characters dynamically: Green (>80), Yellow (70-80), Red (<70).
4. Tooltips: Allow users to click on a poorly pronounced character/phoneme to see their specific score and a helpful hint on how to shape their mouth for that accent (RP vs GA).
5. Game Elements: Include an XP progress bar that animates and plays a sound effect when a user passes a sentence milestone. Use TailwindCSS for smooth transitions.

# HOW THIS MAPS TO THE REPOSITORY

Read `AGENTS.md` first, and `frontend/AGENTS.md` about this version of Next.js. The prompt above was
written before the repository had its layout. Where they differ, follow this section.

- **Location.** `/frontend/components/PracticeArena.tsx` is
  `frontend/src/features/practice/practice-arena.tsx`, exporting `PracticeArena`. It replaces the
  `PracticeSession` placeholder. Microphone code goes in `frontend/src/features/recorder/`, behind
  the `Recorder` interface in `src/contracts/recorder.ts`.
- **Edit only** those two folders and `frontend/src/app/(member)/practice/page.tsx`. If something
  else must change, do not change it: describe it in your report.
- **Features may not import each other.** The page composes them: it loads the queue
  (`features/srs`) and progress (`features/progress`), and passes data, callbacks and
  `createRecorder` to `PracticeArena` as props. The recording hook lives in `practice` and takes
  the injected recorder.
- **Data.** Use the generated types in `@/contracts`. Submitting returns a `pending` attempt; poll
  it until `graded` or `failed`, with a time limit. `PhonemeScore.word_index` and `phoneme_index`
  point into `Exercise.words`. `xp_awarded` and `new_level` come with the graded attempt.
- **Hints** are static text in `features/practice`, per accent and phoneme symbol. Cover every
  symbol in `backend/app/modules/grading/phonemes.py` (read it, do not edit it), and add a test
  that fails if one is missing.
- **The backend cannot serve this page yet:** `content` and `practice` return 501. Develop against
  mocked responses that match `contracts/openapi.json`, and make the page show a clear message
  when the API fails. Do not add mock data or demo routes to the app itself.

# WHAT TO GET RIGHT

- **Recording.** Capture with an AudioWorklet, loaded from a Blob URL because the Docker image does
  not ship a `public` folder. Do not assume the device runs at 16 kHz, and low-pass before
  downsampling so high frequencies do not alias into speech. Turn off echo cancellation and noise
  suppression, which alter consonants. Release the microphone on stop, cancel, error and unmount.
  Handle denied permission, no device, and insecure pages. Stop automatically well below the
  2 MB upload limit.
- **Letters to sounds.** English spelling is irregular ("though", "x" is two sounds, silent "e").
  Align each word's letters with its phonemes by dynamic programming over common spellings, colour
  letter groups, leave silent letters neutral, and never drop a scored phoneme. When one group
  holds several phonemes, colour it by the lowest and show them all. Keep this a pure, well tested
  function.
- **Thresholds.** Exactly 70 and 80 are yellow, as in the backend's scheduler.
- **Accessibility.** Colour must not be the only signal. Letter groups with a score are buttons that
  work by keyboard and touch; popovers close with Escape. Contrast must be readable, status changes
  announced, and `prefers-reduced-motion` respected.
- **Honest feedback.** The grader does not verify an accent and is not calibrated on learners. Do
  not claim the learner "has" an accent. Show `heard` only when it differs from `expected`.
- **Errors.** Give a helpful message for each `error_code`: `invalid_audio`, `too_short`,
  `no_speech`, `clipped`, `internal_error`, and a default.
- **Sounds** are synthesised with Web Audio: no audio files. Play one when a sentence passes (overall
  above 80) and a different one on level-up. Include a mute button that is remembered.
- **XP bar** must animate correctly across a level-up, and be right after a page reload.
- React: no state updates after unmount, no stale poll overwriting a newer attempt, no double
  submission.

# HOW TO VERIFY

- Unit tests with vitest (`*.test.ts` next to the code) for resampling, WAV encoding, letter
  alignment, thresholds and XP animation steps. Check the WAV with Python's `wave` or `soundfile`.
- Run the real page in Chromium with Playwright, API calls mocked by route interception, and a fake
  microphone (`--use-fake-device-for-media-stream --use-fake-ui-for-media-stream
  --use-file-for-fake-audio-capture=<wav>`). Check the uploaded file, results, popovers, keyboard
  use, errors and level-up. Look at screenshots on desktop and phone widths and fix what looks bad.
- Keep Playwright and its scripts out of the repository.

# LIMITS

- Never read or print `.env`; it holds real credentials. Do not commit or push.
- Do not add dependencies. Stop only the servers you started.
- Before finishing, run `make -j2 check` from the repository root and fix what fails in your files.

# REPORT

State what works and how you verified it, the paths of two or three screenshots, anything untested
or uncertain, and any change needed outside your files.
