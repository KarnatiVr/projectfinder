# Karma Sphere

People with little or no project experience join a small team led by a mentor, set the project up themselves, build it,
and get it reviewed by another mentor. React + TypeScript in `frontend/`, FastAPI + Postgres in `backend/`, shipped as one Docker image.

## Commands

| What | Where | Command |
|---|---|---|
| Database | root | `docker compose up -d` |
| API | `backend/` | `uvicorn app.main:create_app --factory --reload` |
| Website | `frontend/` | `npm run dev` |
| Sample data | `backend/` | `python -m app.seed` |
| New migration | `backend/` | `alembic revision --autogenerate -m "what changed"` then `alembic upgrade head` |
| Check backend | `backend/` | `ruff format . && ruff check . && mypy app && pytest` |
| Check frontend | `frontend/` | `npm run format && npm run lint && npm test && npm run build` |

Tests need a separate, empty database in `TEST_DATABASE_URL`. They wipe it.

## Backend

`api/routes` → `services` → `repositories` → `models`. Each layer only calls the next one.

- `domain/` holds the rules (matching, levels, check-ins, accountability, lists of choices) as plain Python with no
  database. Change a rule here, and its test in `tests/test_domain.py`.
- `services/` decide what may happen. They raise an `AppError` with a sentence people can act on, and commit once
  through the `UnitOfWork`.
- `services/presenter.py` turns rows into responses. It decides who sees what.
- `api/dependencies.py` is the only place that builds services.
- Time comes from `Clock`, email from `EmailSender`, GitHub sign-in from `GitHubClient`, and everything about a team's
  repository, scan and live site from `Checks`, so tests can replace them.

## Frontend

- `api/types.ts` mirrors `backend/app/schemas`. Change both together.
- `useLoad(path)` reads, `useSubmit()` writes and holds the error to show.
- Shared looks live in `styles/global.css`. Page-only styles go in a `.module.css` beside the page.
- Navigation is at the top, never a sidebar. Check every page at 390px wide.
- The look is made for developers: dark, precise, with match results shown line by line in green and red
  (`MatchLines`). `--mono` is only for those lines, scores and counts.
- The words are for everyone. Never use developer slang for what the product does: no merge, diff, branch, commit,
  query or ping. In the team space, name the real tools and
  explain them, because learning them is why people are there. Say "match", "missing", "ask to join", "weekly update", "teammates confirm your work".
- Someone who has never seen the site must know from the first screen what they get. No made-up numbers.
- `.frame` marks the one thing on a page that needs an answer.

## Rules that must stay true

- An email or mobile number never appears in anything another person can read. `PublicProfile` has neither.
- Passwords and keys go in `backend/.env` or the host's settings. Never in code, chat, logs or commits.
- GitHub sign-in never joins an existing account by email. The owner logs in first, then connects.
- Blocked people never see each other's profiles, projects or requests.
- Leaving in the trial week, or because the owner went quiet, leaves no mark.
- Links from people must be `http` or `https` (`WebLink`), and open with `rel="noopener noreferrer nofollow"`.

## How a project runs

1. Only mentors start projects. The mentor writes the requirements ("it's finished when…") and the tasks.
2. The team does the setup checklist without a template. That is the experience we offer, so never automate it for them.
3. A teammate picks up a task and finishes it with a commit that is on the main branch. The mentor can send it back.
4. We read commits once a day to notice stuck teams. Commit counts never score, rank or compare people.
5. The team hands in. A mentor who was never on the team tests every requirement, and approves with a rank or sends it
   back. SonarQube passes an almost empty project, so a person always decides.
6. Approved projects go to the showcase. Teammates confirm each other's part for the public profile.

An admin is somebody whose connected GitHub name is in `ADMIN_GITHUB_LOGINS`. Never decide that by email: nobody has
confirmed those.

## Plan

1. Launch, free, with mentors, setup checklist, reviews and showcase (this version)
2. Payments, mobile codes, LinkedIn, email alerts, karma, badges, streaks
3. Full mentor and member profiles, members becoming mentors, communities
4. Hiring: startups search people by finished work, skill tests

Don't build ahead of the current phase.
