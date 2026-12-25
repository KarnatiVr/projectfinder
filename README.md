# Karma Sphere

Join a real team, finish a project, and have your work confirmed by the people you built it with.

This is phase 1. Mentors start projects and write what has to work. Teams set everything up themselves with a checklist
(GitHub, pipeline, SonarQube, Neon, hosting), finish tasks with commits, and hand in. Another mentor reviews and ranks
the project before it appears in the showcase. Everything is free.

## Run it on your computer

You need Python 3.11 or newer, Node 22 and Docker Desktop. Use a new terminal for each part.

**1. Database**, in the main folder. If Be the architect's database is running, stop it first: both use port 5432.

```
docker compose up -d
```

**2. API**

```
cd backend
python -m venv .venv
.venv\Scripts\activate
pip install -e ".[dev]"
copy .env.example .env
alembic upgrade head
python -m app.seed
uvicorn app.main:create_app --factory --reload
```

On Mac or Linux, use `source .venv/bin/activate` and `cp`.

**3. Website**

```
cd frontend
npm install
npm run dev
```

Open http://localhost:5173. The seed step prints sample people you can log in as. Password reset emails are printed in
the API's terminal.

Ran an older version before? Empty the old samples first: `docker compose down -v`, then start again from step 1.

## Mentors

On your computer: `python -m app.mentors somebody@example.com`. The samples Ravi and Farida already are.

Online, you do it in the site. Put your GitHub name in `ADMIN_GITHUB_LOGINS`, connect GitHub in your profile, then open
a person's profile and choose "Make a mentor". You need at least two mentors, because nobody reviews their own team.

## GitHub sign-in

GitHub buttons stay hidden until you add keys. The live site needs them: with keys, everybody has to connect GitHub
before joining a team, and we may read public repositories 5,000 times an hour instead of 60.

1. On GitHub, open Settings, Developer settings, OAuth Apps, New OAuth App.
2. Homepage: `http://localhost:5173`. Callback: `http://localhost:5173/api/auth/github/callback`.
3. Put the client ID and secret in `backend/.env`, and start the API again.

The live site needs its own OAuth app, with its own address in both places.

## Put it online with Render

1. Create a free Postgres database on Neon.
2. Push this folder to a GitHub repository. On Render: New, Blueprint, pick the repository. `render.yaml` holds the
   settings, and Render asks you for `DATABASE_URL`.
3. Add the rest later under Environment. Type secrets there yourself, never in chat or code.

| Name | Value |
|---|---|
| `DATABASE_URL` | the address your database gives you |
| `APP_URL` | only for your own domain: its `https://` address, no slash at the end |
| `SMTP_HOST`, `SMTP_PORT`, `SMTP_USERNAME`, `SMTP_PASSWORD` | from your email service. Render's free plan blocks ports 465 and 587, so use Brevo with port `2525` |
| `EMAIL_FROM` | `Karma Sphere <an address your email service has verified>` |
| `GITHUB_CLIENT_ID`, `GITHUB_CLIENT_SECRET` | from the live site's OAuth app |
| `ADMIN_GITHUB_LOGINS` | your GitHub name |
| `JOBS_TOKEN` | Render makes this one itself, for the daily check |
| `MODERATOR_EMAIL` | optional, where reports are sent |

The database is set up on every start. A free service sleeps when nobody uses it, so the first visit after a break is
slow.

### The daily check

In your GitHub repository, open Settings, Secrets and variables, Actions. Add `APP_URL` and `JOBS_TOKEN` with the same
values as on Render. `.github/workflows/daily.yml` then runs every morning at about 8:00 in India. Start it once by hand
from the Actions tab to see that it works.

## Before you invite people

- Take one small project of your own through the whole checklist, from the repository to the review. The checks of
  GitHub, SonarQube and live sites were built from their documentation and have not met a real project yet.
- Have at least two mentors, better three. Each can lead two teams at a time.

- Read the Privacy and Terms pages (`frontend/src/pages/legal`). They describe what the code does, but nobody with legal
  training has checked them.
- Decide who reads reports, and set `MODERATOR_EMAIL`.
- Have two or three projects ready, so the first visitors have something to join.
