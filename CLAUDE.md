# Campus Lost and Found

Django 5.2 site where students and faculty post lost and found items and claim them.
Faculty moderate posts; the Admin handles reported accounts. Spec: `prd/lost-and-found.md`.
Phased plan: `plans/lost-and-found.md` (one phase per commit, run with `/implement`).
Stack: SQLite, Django templates + HTMX (`django-htmx`), Bootstrap 5, Pillow for photos.

## Commands (repo root, managed with uv; never pip)

- `uv run python manage.py runserver`: dev server at http://127.0.0.1:8000/
- `uv run pytest`: all tests; one file, e.g. `uv run pytest items/tests/test_claims.py`
- `uv run ruff format .` and `uv run ruff check .`: config in `pyproject.toml`
- `uv run python manage.py makemigrations` / `migrate`; check with `makemigrations --check --dry-run`
- `uv run python manage.py createsuperuser`: always gets the Admin role
- `uv run python manage.py seed_demo`: demo data (needs an Admin; refuses with `DEBUG` off;
  safe to rerun). Demo password `demo-pass-123`; users listed in `README.md`
- `uv add <pkg>` / `uv add --dev <pkg>`: add dependencies

## Layout

- **config**: settings and root URLs. `AUTH_USER_MODEL = "accounts.User"`, `TIME_ZONE`
  is `America/Chicago`, uploads go to `MEDIA_ROOT` (`media/`). URL namespaces `items:`, `accounts:`.
- **accounts** (`/accounts/`): custom `User` with `role` (STUDENT / FACULTY / ADMIN) and
  `suspended_until` (`is_suspended`, `is_permanently_suspended`; permanent = ~100 years).
  `InviteCode` makes a signup Faculty (one-time, no expiry). `AccountReport.file`,
  `.dismiss`, `.suspend` (a suspension never shortens a later one).
  - `decorators.py`: `not_suspended` (login + blocks suspended users, redirects to
    Browse with a message) and `role_required(*roles)` (login + 403 for other roles).
- **items** (`/`): `Tag` (fixed set, seeded by migration 0002), `Item`, `Claim`,
  `RejectionNotice`.
  - Item status: PENDING → (approve) OPEN → (claim) CLAIMED → (mark returned) RETURNED;
    reject claim sends CLAIMED back to OPEN. Rejecting a pending post deletes it and
    leaves a `RejectionNotice`. Editing an OPEN post sends it back to PENDING.
  - All workflow rules live on the model methods: `approve`, `reject`, `claim`,
    `reject_claim`, `mark_returned`, `edit`, `delete_by`, plus `check_can_edit`,
    `check_can_delete`, `is_visible_to`. They raise `ValidationError`; views catch it
    and show the message. Never change `status` by hand in views, or in `seed_demo`.
  - `listing.py`: `filter_items(form)` for the public Browse page (search, type,
    location, status, tags, `SORT_ORDERS`, `PER_PAGE = 12`). It never lists PENDING.
  - `context_processors.nav_badge`: "My posts (N)" = items with an active claim plus
    undismissed rejection notices.
  - `management/commands/seed_demo.py`: builds demo data through the model methods.
- **templates/** (project level): `base.html`, `items/`, `accounts/`, `registration/`,
  shared `partials/`; HTMX fragments in `items/partials/` (for example `results.html`).
  CSS in `static/css/app.css`.

## Rules worth knowing

- Pending posts are seen only by their owner, Faculty and the Admin; anyone else
  gets 404 (not 403). Use `Item.is_visible_to`.
- Moderators (Faculty or Admin) can't approve or reject their own post.
- Only OPEN items can be claimed; owners can't claim their own; a claimant whose
  claim was rejected can't claim that item again. One ACTIVE claim per item (DB constraint).
- Claim messages are private: only the poster and the Admin see them.
- The poster or the Admin settles a claim. The owner can't delete while CLAIMED; the Admin always can.
- Suspended users can browse and settle their existing posts but can't create or change
  anything. Wrap such views in `@not_suspended`.
- Dates can't be in the future (campus local date); photos are 5 MB or smaller.

## Tests and conventions

- pytest + pytest-django; tests in `accounts/tests/` and `items/tests/`, one module
  per area (model rules in `test_claims.py`, views in `test_claim_views.py`, ...).
- Shared fixtures in `conftest.py`: `student`, `other_student`, `suspended_student`,
  `faculty`, `admin`, `make_item(owner, status=..., **fields)`. Media goes to a tmp dir.
- Test model rules directly, then views with the Django test client.
- Ruff: line length 88, rules E, F, I, B, UP, DJ; migrations excluded.
- `prototypes/` is throwaway reference material; never import from it.
- Update `PROMPTS.md` only when asked; entries go newest **last** (per its header).
- No email: password resets go through `manage.py changepassword <username>`.
