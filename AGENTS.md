# Pronunciation trainer

Self-hosted website for practising English pronunciation in Received Pronunciation (`en-GB-RP`)
or General American (`en-US-GA`). Recordings are graded with Wav2Vec2 and DTW, and exercises are
scheduled with spaced repetition.

**Status:** every module and page is implemented.

## Commands

```sh
make setup              # backend/.venv (without the ML packages) and node_modules
make migrate            # create or update the development database and its exercises
make content            # after editing the exercises in content/data/source.toml (needs ML packages)
make contract           # after changing backend/app/contracts or a route
make -j2 check          # lint, types, tests, import rules, contract freshness

cd backend && .venv/bin/uvicorn app.main:app --reload    # :8000, docs at /docs
cd frontend && npm run dev                               # :3000, proxies /api to :8000
cd backend && .venv/bin/pip install --extra-index-url https://download.pytorch.org/whl/cpu -e '.[dev,ml]'  # grading only
```

## Structure and ownership

One agent per row. Work only inside your directory.

| Directory | Owns | Tables |
|---|---|---|
| `backend/app/modules/auth/` | accounts, email verification, session cookies, password reset | `users`, `pending_registrations`, `auth_sessions`, `password_reset_tokens` |
| `backend/app/modules/content/` | phonemes, exercises, reference audio | `phonemes`, `exercises` |
| `backend/app/modules/practice/` | recordings, attempts, running the grading task | `attempts` |
| `backend/app/modules/grading/` | Wav2Vec2, alignment, DTW, scoring | none |
| `backend/app/modules/srs/` | review scheduling, practice queue | `user_phoneme_mastery`, `user_score_history` |
| `backend/app/modules/gamification/` | XP, levels, streaks | `user_progress`, `xp_events` |
| `frontend/src/features/<name>/` | UI and API calls for one feature | |
| `frontend/src/app/` | pages; the only place that combines features | |

Shared files. A change here affects several owners, so make it on its own, before the work that
needs it:

| Path | Role |
|---|---|
| `backend/app/contracts/` | **Source of truth**: HTTP schemas, and `ports.py` for module-to-module calls |
| `backend/app/{core,wiring.py,models.py,main.py}` | config, database, email, errors, assembly |
| `backend/migrations/` | database migrations, one linear history |
| `compose.yaml`, `deploy/`, `*/Dockerfile`, `.env.example` | deployment |
| `backend/pyproject.toml`, `frontend/package.json` | dependencies |
| `frontend/src/{lib,contracts}/` | API client, score colours, type names, the `Recorder` and `Player` interfaces |
| `contracts/openapi.json`, `frontend/src/contracts/api.gen.ts` | **Generated.** Never edit by hand |

## Rules

Enforced by `backend/tests/test_boundaries.py` and `frontend/eslint.config.mjs`:

- A backend module imports only itself, `app.contracts`, `app.core` and `app.wiring`. It reaches
  another module through a port obtained from `app.wiring`.
- `grading` imports only itself, `app.contracts` and `app.core.config`: no database, no HTTP. No
  other module imports an ML or audio package (`ML_PACKAGES` in the test).
- A frontend feature never imports another feature. Pages import features through `index.ts`.

- Every API route needs a logged-in user, except those listed in `PUBLIC` in
  `backend/tests/test_contract.py`. A `users` row exists only once its email is verified.

Not enforced automatically:

- Put pages that need a login in `frontend/src/app/(member)/`.
- Never query another module's tables. Foreign keys to them use the table name as a string.
- Services may `flush()` but never `commit()`. The request, or the grading task, owns the
  transaction.
- Raise `AppError` subclasses from services, never `HTTPException`.
- Use `utcnow()` from `app.core.db`; naive datetimes are rejected.
- Put module tests in `backend/app/modules/<name>/tests/`. Shared fixtures, including a logged-in
  `user_client`, are in `backend/conftest.py`.

## Changing the exercises

Edit `backend/app/modules/content/data/source.toml`, run `make content`, and commit it with the
generated `exercises.json` and `audio/`. Phonemes come from `grading/g2p.py`, the symbols the grader knows. Every
deployment loads the file; exercises removed from it are hidden, not deleted.

Sentences are chosen from public corpora of human speech, so that each has a correct recording to
listen to. `make content` downloads missing ones into `data/audio/` (`scripts/recordings.py`),
rejects those the grader scores below 88, and stores where each word is. Change the speaker under
`[speakers.*]` in `source.toml`. The licences require the credits in `data/audio/CREDITS.md` and on
the `/credits` page: update both when adding a source.

## Changing the database

Edit the module's `models.py`, then:

```sh
make migrate
cd backend && .venv/bin/alembic revision --autogenerate -m "describe the change"
make migrate
```

Review the generated file. A test fails if models and migrations differ. If two branches each add
a migration, change `down_revision` in the later one so the history stays linear.

## Deployment

Self-hosting and production run the same `compose.yaml`; only `.env` differs.

```sh
cp .env.example .env    # then edit it
docker compose up -d --build
```

Caddy serves the site, routes `/api` to the backend, and obtains HTTPS certificates. The backend
applies migrations and loads the exercises when it starts, and refuses to start in production without SMTP credentials or
with a non-HTTPS public address (localhost excepted). Run one backend container: migrations and
the grading task both assume it. Back up the `backend` volume, and `postgres` if used.

## How an attempt is graded

1. The browser records 16 kHz mono 16-bit PCM WAV and posts it to `/api/v1/attempts`.
2. `practice` stores a `pending` attempt and returns 202. The client polls `/attempts/{id}`.
3. A background task gets the target from `ContentPort` and calls `GradingPort.grade`.
4. In one transaction it saves the result, updates the review schedule of each phoneme and awards XP. Call `record_attempt` before
   `award_attempt`, always in that order, so parallel attempts cannot deadlock on PostgreSQL.

`DELETE /api/v1/attempts` resets a learner: `practice` deletes the attempts, then calls `reset` on
`SrsPort` and `GamificationPort`. A module that stores new progress must be reset there too.

Grading runs one attempt at a time, on its own thread in the API process (`practice/worker.py`).
Attempts interrupted by a restart are marked as failed when the backend starts, and the learner
records again. Recordings are deleted once graded unless `APP_KEEP_RECORDINGS` is set.

## Known gaps

- **Rate limiting:** emails have a cooldown per address, but nothing limits requests per visitor. A
  script could guess passwords, or sign up many addresses and use up the SMTP quota. Add a limit
  before opening the site to the public.
- **Grading capacity:** about 4 GB of memory, and one attempt at a time. The first start downloads a
  1.3 GB model to the `backend` volume. Many simultaneous learners would have to wait.
- **Grading does not verify an accent.** Natives score almost the same against either accent, and
  scoring constants are uncalibrated: they were never compared with human ratings of learners.
- **Short recordings are graded unfairly.** Without context the model drifts to sounds of other
  languages ("up" is heard as Spanish-like "ap"): a third of single words spoken correctly by real
  people scored below 70. Drills of three words are affected too, sentences much less.
- **Licence:** `phonemizer` and eSpeak NG are GPLv3. Check this before distributing the app.
- **Rhythm and melody are not graded.** `SCORE_PROSODY` in `grading/scoring.py` is off, because the
  DTW rhythm score punished correct speech: British natives compared with the reference speaker
  scored 73 on average and as low as 20. Pitch, stress and loudness are not measured at all.
- **Drills have no recording to listen to**, only sentences do.
