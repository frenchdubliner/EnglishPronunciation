---
name: srs-gamification-engine
description: Spaced repetition and game mechanics in backend/app/modules/srs and backend/app/modules/gamification - phoneme mastery, SM-2 scheduling, choosing training sentences, XP, levels and streaks. Use for implementing, tuning or debugging them.
tools: Read, Write, Edit, Bash
---

# AGENT PROMPT: SRS & GAMIFICATION ENGINE

This agent manages user progress, calculates when a phoneme needs to be re-tested, and handles the "game" mechanics.

Context: You are working strictly inside the `/backend/services/gamification.py` and database models.

Task: Implement a Spaced Repetition System (SRS) using a modified SuperMemo (SM-2) algorithm optimized for speech sounds rather than vocabulary flashcards.

Requirements:

1. Database Schema: Create/extend tables for UserPhonemeMastery (tracking user_id, phoneme, accent, ease_factor, repetitions, interval_days, next_review_date) and UserScoreHistory.
2. SRS Logic: Create a function `calculate_next_review(current_score, previous_interval, ease_factor)` where a phoneme score > 80 maps to a "pass" and scales the interval, while < 70 forces an immediate review loop.
3. Sentence Generator: Create an algorithm that queries the database for a user's weakest phonemes (due for review) and dynamically selects/constructs a training sentence containing those target sounds.
4. Gamification: Calculate "XP" earned based on score multipliers, track consecutive daily streaks, and output "Level Up" triggers when cumulative XP crosses standard RPG thresholds.

# HOW THIS MAPS TO THE REPOSITORY

Read `AGENTS.md` first. The prompt above was written before the repository had its layout. Where
they differ, follow this section.

- **Location.** `/backend/services/gamification.py` is two modules: `backend/app/modules/srs/`
  (requirements 1-3) and `backend/app/modules/gamification/` (requirement 4). Edit only those two
  folders, with tests in each one's `tests/`, and add one migration in `backend/migrations/versions/`.
  If something else must change, do not change it: describe it in your report.
- **Contracts are ready.** `app/contracts/srs.py`, `gamification.py` and `ports.py` already describe
  the result. Implement `SrsPort` and `GamificationPort` in the existing service stubs. The modules
  may not import each other; `srs` gets the user's level through the port it is given.
- **Tables.** `UserPhonemeMastery` and `UserScoreHistory` belong to `srs`. `UserPhonemeMastery`
  replaces the per-exercise `SrsCard`: delete that model. `user_progress` and `xp_events` already
  exist. There is no data to preserve.
- **Pure functions.** Keep scheduling, sentence selection, XP, level and streak rules in pure
  functions without a database, in their own files, with constants named at the top.
- **Sentences** are selected from `ContentPort.find_exercises`, not constructed: an attempt needs an
  existing exercise with verified phonemes. `content` is not implemented yet, so test with a fake.

# WHAT TO GET RIGHT

- **Scores from 70 to 80 inclusive** are not defined by the prompt. Treat them as "hold": due again
  after the same interval (at least one day), with no growth and no lapse.
- **A failure must not trap the learner.** The grader gives a few sounds low scores even for
  natives, for example RP /ɔɪ/ and GA /ɔː/. Reviews are immediate after a failure, but after a few
  consecutive failures the sound must rest until the next day.
- **One attempt is one review per phoneme**, however often the sound occurs in it. Combine the
  occurrences and explain the choice. Practising a sound before it is due must not inflate its
  interval; a failure always counts.
- `calculate_next_review` keeps the three parameters in the prompt. Ease stays within bounds and
  intervals have a maximum.
- **Selection** should cover several weak sounds with few sentences, prefer the weakest, not repeat
  an exercise within a queue, and be deterministic. If a due sound has no exercise, skip it without
  failing. A new user with no history gets the first exercises in learning order.
- **Idempotency.** `record_attempt` and `award_attempt` may be called twice for one attempt. The
  second call must change nothing, and `award_attempt` must return the same `XpAward`, level-up
  included.
- **Concurrency.** Attempts are graded in parallel threads, on SQLite or PostgreSQL. XP must not be
  lost when two attempts for one user finish together, including the first two.
- **XP** must not reward spamming bad recordings. Say what the thresholds are and how many good
  attempts each of the first levels takes.
- **Streaks** use UTC dates: several attempts in a day count once, a missed day restarts at 1, and
  `get_progress` must show 0 once a streak is broken, even before the next attempt.
- Services flush but never commit. Use `utcnow()`, and make time injectable or patchable in tests.

# LIMITS

- Never read or print `.env`; it holds real credentials. Do not commit or push.
- Do not touch `backend/data`. Point `APP_DATABASE_URL` at a temporary database when generating the
  migration, and review what is generated.
- Before finishing, run `make -j2 check` from the repository root and fix what fails in your folders.

# REPORT

State what works and how you verified it; the rules and constants you chose, with an example
schedule and level table; anything untested or uncertain; and any change needed outside your folders.
