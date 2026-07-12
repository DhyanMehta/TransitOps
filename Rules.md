# PROJECT RULES — READ BEFORE EVERY TASK. THESE ARE NOT SUGGESTIONS

## Database — Neon Postgres, NO migration tool

- We are NOT using Alembic or any migration tool. Tables are created via
  SQLAlchemy's Base.metadata.create_all() at startup, or via an explicit
  init_db script — nothing else.
- Once a table is created and I have confirmed it, its structure is FROZEN.
  NEVER add, remove, rename, or retype a column on your own initiative.
- NEVER create a new table without being explicitly asked to.
- If a feature seems to require a schema change, STOP, explain exactly what
  change is needed and why, and WAIT for my explicit confirmation before
  touching any model file.
- All DB access goes through SQLAlchemy async models + repository/service
  functions. No raw inline SQL in route handlers, no ORM queries written
  directly inside routers.
- Connect to Neon using a single DATABASE_URL from .env, asyncpg driver,
  SSL required, pool_pre_ping=True (Neon drops idle connections).

## Naming & Code Consistency

- Python: snake_case for variables/functions/files, PascalCase for classes only.
- JS/TS: camelCase for variables/functions, PascalCase for components/types.
- One canonical name per concept, per language. Never introduce a second
  variable that differs only by casing or a synonym. Search the codebase for
  an existing name before inventing a new one.
- No unused imports, no dead code, no commented-out blocks left behind.
- No magic strings for statuses/roles — use Enums or constants.

## Anti-Hallucination — CRITICAL

- Never invent a library function, package, or API that you are not certain
  exists. If unsure whether a package/method exists, say so and verify
  (check installed version, check docs) before using it.
- Never claim a feature is "done" or "working" without actually running it
  and observing the result (start the server, hit the endpoint, load the
  page in browser). If you cannot verify, say explicitly that it is unverified.
- If a task's requirements are ambiguous, ask a clarifying question rather
  than guessing and proceeding.
- Do not fabricate file contents, error messages, or test results in your
  explanations — only report what you actually observed.

## Looping / Completion Discipline

- Treat every task as incomplete until: (1) the code runs with no errors,
  (2) the specific behavior requested has been manually verified to work
  end-to-end, and (3) there are no leftover TODOs for THIS task's scope.
- If something fails, keep iterating and fixing it yourself before reporting
  back — don't stop at the first error and hand it back to me unless you are
  genuinely blocked (missing credential, ambiguous requirement, needs a
  decision only I can make).
- When you finish a task, give a short summary of exactly what you verified
  (e.g. "ran uvicorn, hit POST /auth/signup with curl, got 200 and email
  sent log line") — not just "done."

## Backend Architecture (FastAPI)

- Structure: routers/ -> services/ -> repositories/ -> models/, schemas/ for
  Pydantic request/response models. Routers stay thin, no business logic.
- Every endpoint has explicit Pydantic request AND response models.
- Every DB or external-call (e.g. email) function has explicit try/except
  with meaningful errors — never a bare except or silent pass.
- Config via a single pydantic-settings Settings class reading .env — never
  scattered os.environ calls.
- Secrets only via .env, never hardcoded, never committed.
- Password hashing via passlib/bcrypt. JWT via python-jose.

## Frontend / UI — professional, not AI-generated looking

- No purple/blue hero gradients, no untouched default shadcn theme.
- Accent color: muted violet #714B67 (Odoo-inspired) + neutral grays only,
  defined once as CSS variables / tailwind config, used everywhere — never
  re-picked per page or component.
- Icons: lucide-react only, no emoji as UI icons.
- Every data view needs loading, empty, and error states — never a blank screen.
- Consistent Tailwind spacing scale, no arbitrary one-off px values.
- Max 2 font weights per page, real hierarchy, not everything bold/same size.
- Reference dense professional SaaS admin UI (Linear, Odoo, Notion), not
  marketing/landing-page layouts.

## Workflow Discipline

- Use Planning mode for anything touching models, auth, or 2+ files. Show
  the plan before implementing.
- Do not refactor or "improve" code outside the scope of the current task.
- After every feature, actually run it and confirm before marking complete.

## Environment Setup — venv is MANDATORY

- Backend MUST run inside a Python virtual environment. NEVER install
  packages globally, NEVER run uvicorn outside an activated venv.
- Before any backend task (install, run, test), the workflow is strictly:
  1. Check if backend/venv exists. If not, create it: python -m venv venv
  2. Activate it (source venv/bin/activate on Mac/Linux, .venv\Scripts\activate
     on Windows) — every terminal command for the backend runs inside this
     activated venv, no exceptions.
  3. Install/update dependencies: pip install -r requirements.txt
  4. Only then run the server: uvicorn app.main:app --reload
- If requirements.txt changes (new dependency added), reinstall inside the
  venv immediately — do not leave the venv out of sync with requirements.txt.
- Add backend/venv/ to .gitignore — never commit the venv folder.
- If a command is run and it's unclear whether the venv is active, verify
  first (check `which python` points inside venv) rather than assuming.




TransitOps — RULES.md

Hard constraints. Read alongside CONTEXT.md and ENDPOINTS.md. If an instruction
you're about to follow contradicts one of these, stop and flag it — do not proceed
with a "reasonable" interpretation.

Scope


Backend only. Do not create, edit, or delete anything under frontend/ or any
React/Vite files in this task.
Do not build a signup endpoint. No public registration exists in this app.
Do not build a role-permission update endpoint. Permissions are fixed at seed
time — no PUT/PATCH for role_permissions, anywhere, under any role, ever.
Do not build PDF export, email reminders, dark mode, document management, driver
login, or any item listed under CONTEXT.md §10. If unsure whether something is
in scope, check CONTEXT.md §9/§10 before writing it.


Database


Drop and recreate all tables from transitops_schema.sql exactly as written.
Do not modify that file. Do not add columns "for flexibility."
Never write directly to trips.distance_km — it is a generated column.
Never write directly to vehicles odometer — there is no stored odometer column.
Current odometer is always a computed query, never a field you set.
Never expose users.password_hash in any API response, ever, under any
serialization path.


Business logic


Status fields (vehicles.status, drivers.status, trips.status,
maintenance_logs.status) are never set directly from a generic PUT/PATCH body.
They only change through the specific cascade endpoints defined in
ENDPOINTS.md (dispatch, complete, cancel, maintenance create/close, retire,
suspend, reinstate).
Every cascade that touches more than one table (dispatch, complete, cancel,
maintenance create/close) must run inside a single atomic DB transaction. No
partial writes on failure.
Revenue is calculated once, at trip completion, and never recalculated later —
not even if vehicles.rate_per_km changes afterward.
Run the 5 dispatch preconditions (CONTEXT.md §7.1) in full before touching any
row. Return the specific failing reason, not a generic 400.


Code hygiene


Separate routers (HTTP layer) from services (business logic/cascades). Cascade
logic belongs in app/services/, not inline in route handlers — this is what
keeps the transaction logic testable and prevents duplicate rule
implementations drifting out of sync across endpoints.
Every DB query goes through the ORM/parameterized queries. No raw string-built
SQL, ever — this is a hard rule regardless of how "read-only" a query looks.
All role/permission checks read from the seeded role_permissions table via a
single shared dependency (app/core/permissions.py). Do not hardcode
if role == "Fleet Manager" checks inside individual route handlers.
If you find yourself about to add a field, table, endpoint, or status value not
listed in CONTEXT.md, ENDPOINTS.md, or transitops_schema.sql — stop. Flag
it instead of inventing it.