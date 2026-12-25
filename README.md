# Karma Sphere

Join a real team, finish a project, and have your work confirmed by the people you built it with.

This is phase 1: accounts, profiles with proof, a personal feed, search, projects, requests, team spaces with weekly
check-ins, finished work on public profiles, blocking and reporting. Everything is free.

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

## GitHub sign-in (optional)

GitHub buttons stay hidden until you add keys.

1. On GitHub, open Settings, Developer settings, OAuth Apps, New OAuth App.
2. Homepage: `http://localhost:5173`. Callback: `http://localhost:5173/api/auth/github/callback`.
3. Put the client ID and secret in `backend/.env`, and start the API again.

The live site needs its own OAuth app, with its own address in both places.

## Put it online with Render

1. Create a free Postgres database. Render deletes its free databases after a while, so Neon or Supabase is safer for
   real users.
2. Push this folder to a GitHub repository. On Render: New, Web Service, pick the repository, Docker, Free.
3. Health check path: `/api/health`.
4. Add these under Environment. Type secrets there yourself, never in chat or code.

| Name | Value |
|---|---|
| `DATABASE_URL` | the address your database gives you |
| `ENVIRONMENT` | `production` |
| `APP_URL` | the site's `https://` address, no slash at the end |
| `SMTP_HOST`, `SMTP_PORT`, `SMTP_USERNAME`, `SMTP_PASSWORD` | from your email service. Render's free plan blocks ports 465 and 587, so use Brevo with port `2525` |
| `EMAIL_FROM` | `Karma Sphere <an address your email service has verified>` |
| `GITHUB_CLIENT_ID`, `GITHUB_CLIENT_SECRET` | optional, from the live site's OAuth app |
| `MODERATOR_EMAIL` | optional, where reports are sent |

The database is set up on every start. A free service sleeps when nobody uses it, so the first visit after a break is
slow.

## Before you invite people

- Read the Privacy and Terms pages (`frontend/src/pages/legal`). They describe what the code does, but nobody with legal
  training has checked them.
- Decide who reads reports, and set `MODERATOR_EMAIL`.
- Start two or three real projects yourself, so the first visitors have something to join.
