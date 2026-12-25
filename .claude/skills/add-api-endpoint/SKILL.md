---
name: add-api-endpoint
description: Add or change an API endpoint in the Karma Sphere backend, from the rule to the frontend type. Use for any new route, field or database column.
---

1. **Rule.** If it decides something without the database, write it in `app/domain/` with a test.
2. **Database.** Change `app/models/`, run `alembic revision --autogenerate -m "…"`, and read the file it wrote.
   Existing rows need a value for a new required column.
3. **Queries** go in `app/repositories/`. Nothing else touches the session.
4. **Service.** Check who is asking first. Answer "not found" for things that aren't theirs, so nobody learns they exist.
   Lock the project (`get(id, for_update=True)`) when two people could take the same thing. Commit once at the end.
5. **Schema** in `app/schemas/`, using the types in `fields.py`. Never return an email or mobile number of someone else.
   If a new field can be filled in wrongly, add its sentence to `FIELD_MESSAGES` in `app/main.py`.
6. **Route** in `app/api/routes/`, only calling the service. Use `CurrentUser`, or `Viewer` when visitors may see it.
   Add a `Limit` if it can be used to spam people.
7. **Tests** in `tests/`: it works, it refuses the wrong person, and it refuses bad input. Use `make` and `team`.
8. **Frontend:** mirror the schema in `src/api/types.ts`.

Finish with the backend checks in CLAUDE.md, and `alembic check`.
