# English pronunciation trainer

A website you host yourself to practise English pronunciation, in British (Received
Pronunciation) or General American English. You listen to a sentence, record yourself, and see
which sounds need work. The site chooses your next exercises from your results and tracks your
progress.

- [Install](#install)
- [Update after a change](#update-after-a-change)
- [Everyday commands](#everyday-commands)
- [Back up and restore](#back-up-and-restore)
- [Put it on the internet](#put-it-on-the-internet)
- [Troubleshooting](#troubleshooting)
- [Develop](#develop)

## Install

You need:

- [Docker](https://docs.docker.com/get-started/get-docker/) with Docker Compose, and Git
- about 4 GB of free memory and 10 GB of free disk space
- an email account that can send mail, because new users must confirm their address. For Gmail,
  turn on 2-Step Verification, then create an
  [app password](https://myaccount.google.com/apppasswords). Your normal password will not work.

**1. Download the code**

```sh
git clone https://github.com/frenchdubliner/EnglishPronunciation.git
cd EnglishPronunciation
```

Run every command in this README from this folder.

**2. Create your settings file**

```sh
cp .env.example .env
```

Open `.env` and fill in these two lines, writing the app password without spaces:

```sh
APP_SMTP_USERNAME=you@gmail.com
APP_SMTP_PASSWORD=your-app-password
```

`.env` contains your password. Git ignores it; never share or commit it.

**3. Start the site**

```sh
docker compose up -d --build
```

The first start takes a while: it builds the site, then downloads a 1.3 GB speech model. You can
follow it with `docker compose logs -f backend` (Ctrl+C stops the log, not the site).

**4. Open <http://localhost>**, create an account and click the link in the email you receive.

## Update after a change

The site runs from a built copy of the code, so a change appears only after a rebuild.

| What changed | Run |
|---|---|
| Code you edited on this computer | `docker compose up -d --build` |
| A new version on GitHub | `git pull`, then `docker compose up -d --build` |
| Only `.env` | `docker compose up -d` |
| `deploy/Caddyfile` | `docker compose restart proxy` |

Then reload the page with Ctrl+Shift+R (Cmd+Shift+R on a Mac).

Accounts and progress are kept. Database changes are applied automatically when the backend
starts, so [make a backup](#back-up-and-restore) before installing a new version. Recordings
being graded during an update are marked as failed, and have to be recorded again.

Old builds use disk space. To remove images that no container on this computer uses any more,
including those left by other projects:

```sh
docker image prune
```

## Everyday commands

| To | Run |
|---|---|
| See whether it is running | `docker compose ps` |
| Read the logs | `docker compose logs -f backend` |
| Stop it | `docker compose stop` |
| Start it again | `docker compose start` |
| Remove the containers but keep the data | `docker compose down` |

The site starts again with Docker after a reboot, unless you stopped it.

> **Warning:** `docker compose down -v` also deletes all accounts and progress.

## Back up and restore

These commands are for the default database, SQLite. The backup holds personal data, so keep it
private. It leaves out the speech model, which is downloaded again if missing.

**Back up** (the site is unavailable for a few seconds):

```sh
mkdir -p backups
docker compose stop backend
docker compose run --rm --no-deps -u root -v "$PWD/backups:/backup" backend \
  tar -czf /backup/backup.tar.gz --exclude=./huggingface -C /data .
docker compose start backend
```

This creates `backups/backup.tar.gz` and replaces any earlier one: rename or copy it elsewhere to
keep it. Save a copy of `.env` too.

**Restore.** This replaces the current accounts and progress. On a new computer, install the site
first.

```sh
docker compose stop backend
docker compose run --rm --no-deps -u root -v "$PWD/backups:/backup" backend \
  sh -c 'test -f /backup/backup.tar.gz && rm -f /data/app.db* && tar -xzf /backup/backup.tar.gz -C /data'
docker compose start backend
```

If you use PostgreSQL, back it up with `pg_dump` instead.

## Put it on the internet

> The site does not yet limit repeated requests: a script could guess passwords or use up your
> email quota. Fix that before opening it to the public.

1. Point a domain name at your server and open ports 80 and 443.
2. Set the address in `.env`:

   ```sh
   APP_PUBLIC_URL=https://pronunciation.example.com
   ```

3. Run `docker compose up -d --build`. The HTTPS certificate is obtained automatically.

HTTPS is required everywhere except on `localhost`, because browsers block the microphone without
it. This is also why you cannot practise from a phone at `http://<your computer's address>`.

`.env.example` explains the other settings: another email provider, other ports, an existing
reverse proxy, PostgreSQL, and running without grading.

## Troubleshooting

| Problem | What to do |
|---|---|
| The page still shows the old version | Rebuild with `docker compose up -d --build`, then reload with Ctrl+Shift+R |
| "Port is already allocated" | Another program uses port 80 or 443. Set `APP_PUBLIC_URL`, `HTTP_PORT` and `HTTPS_PORT` as shown in `.env.example` |
| The backend keeps restarting | Read `docker compose logs backend`. Often the email settings are missing from `.env`, or the address is not `https://` |
| No confirmation email | Check the spam folder, then the app password in `.env`, then the backend log |
| The microphone does not work | Allow it in the browser, and use `http://localhost` or an `https://` address |
| Grading is slow or fails | Check that 4 GB of memory is free. Recordings are graded one at a time, and the first must wait for the model download |

Scores are automatic estimates. Single words and very short exercises are sometimes marked down
even when they are said correctly.

## Develop

You need Python 3.11 or newer, Node.js 22 and `make`.

```sh
make setup      # install dependencies
make migrate    # create the development database

# in two terminals
cd backend && .venv/bin/uvicorn app.main:app --reload
cd frontend && npm run dev
```

Open <http://localhost:3000>; changes appear as you save. This uses its own database, separate
from the Docker one. If `.env` sets `APP_PUBLIC_URL`, links in emails lead to that address.

`make setup` leaves out the large speech packages, so recordings cannot be graded until you add
them:

```sh
cd backend && .venv/bin/pip install --extra-index-url https://download.pytorch.org/whl/cpu -e '.[dev,ml]'
```

Run `make -j2 check` before committing. [AGENTS.md](AGENTS.md) describes the architecture, the
rules for changing each part, how to edit the exercises, and the known gaps.

The credits for the voice recordings are in
[CREDITS.md](backend/app/modules/content/data/audio/CREDITS.md).
