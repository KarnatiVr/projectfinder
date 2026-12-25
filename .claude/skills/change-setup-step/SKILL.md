---
name: change-setup-step
description: Add, change or remove a step in the team's setup checklist (GitHub, pipeline, SonarQube, database, hosting), or allow another hosting service.
---

1. The list and its order are `STEPS` in `backend/app/domain/setup.py`. A step can need a link, or be skippable.
2. What the team reads is `frontend/src/pages/team/setupGuide.ts`, under the same key, plus the button label in
   `Setup.tsx`. Explain why the step matters, then what to do. Never hand out finished files: doing it is the point.
3. If we can check it, add the check to `Checks` and `HttpChecks` in `services/checks.py`, use it in
   `services/setup.py`, and give `FakeChecks` in `tests/conftest.py` the same method.
4. Our server opens the live link. Only add a host to `LIVE_HOSTS` when nobody can point its addresses inside our own
   network. Never follow redirects.
5. Teams that are already building will see a new step as unfinished and can't hand in without it. Decide if that's fair.
6. Test it in `tests/test_building.py`, and the answers of the real service in `tests/test_checks.py`.
