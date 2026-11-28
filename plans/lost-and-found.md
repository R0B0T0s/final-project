# Plan: Campus Lost and Found

> Source PRD: `prd/lost-and-found.md`

## Architectural decisions

Durable decisions that apply across all phases:

- **Stack**: Python 3.12+ managed by `uv`; Django 5.2 LTS; SQLite; Django Templates + HTMX (`django-htmx` for request detection); Bootstrap 5 and HTMX from a CDN in the base template; Pillow; Ruff (format + lint); pytest + pytest-django. Time zone set to the campus local zone; "today" uses timezone-aware local date, "now" uses timezone-aware now.
- **Owning apps**:
  - `accounts`: User, InviteCode, AccountReport; signup, login/logout, report account, Admin reports and invite-codes pages; reusable permission decorators (role required, not suspended).
  - `items`: Item, Tag, Claim, RejectionNotice; listing, detail, create/edit/delete, claim actions, review queue, My posts / My claims, nav-badge context processor, demo seed command.
  - `items` depends on `accounts`, never the reverse. The user model is always referenced through the configurable user-model setting.
- **Models**:
  - `User` (custom, extends Django's abstract user, set as the project's user model before the first migration): `role` (STUDENT / FACULTY / ADMIN, default STUDENT; the single source of truth for app permissions), `suspended_until` (nullable datetime), `is_suspended` property. A custom manager makes superusers role ADMIN.
  - `InviteCode`: unique secure-random code, created_by, created_at, used_by (nullable FK User), used_at (nullable). One-time, no expiry.
  - `AccountReport`: reporter (FK User), reported (FK User), reason, created_at, status (pending / dismissed / suspended) + outcome details.
  - `Item`: type (LOST / FOUND), title, description, location (fixed choices: Library, Cafeteria, Student Center, Dorms, Gym, Classroom Building, Parking, Other), date (not in future), optional photo (items folder, ≤ 5 MB), status (PENDING / OPEN / CLAIMED / RETURNED), owner (FK User), created_at, tags (M2M Tag, optional).
  - `Tag`: name. Fixed set (Electronics, Bags, Keys, Clothing, Wallet, Other) inserted by a data migration.
  - `Claim`: item (FK, cascade), claimant (FK User), message, created_at, status (ACTIVE / REJECTED / ACCEPTED). At most one ACTIVE claim per item.
  - `RejectionNotice`: recipient (FK User), item title, reason, rejected_by (FK User), date, dismissed flag.
- **Business rules**: All lifecycle rules live in Item model methods (create, edit, approve, reject, claim, reject claim, mark returned, delete) that either perform the change or raise a validation error with a friendly message. Views stay thin: call, flash message, redirect.
- **Auth / authorization**: Django built-in auth (username + password, no email, no password reset). Function-based views with `login_required`, POST-only, and two small custom decorators: role required (Faculty/Admin; Admin) and not suspended. Every data-changing action is POST with CSRF. Django's admin site stays superuser-only as a debugging tool.
- **URLs** (app-namespaced, items by integer pk):
  - `/` → `items:list` (listing; GET filter params `q`, `type`, `tag` (repeatable), `location`, `status`, `sort`, `page`)
  - `/items/new/`, `/items/<pk>/`, `/items/<pk>/edit/`, `/items/<pk>/delete/`
  - `/items/<pk>/approve/`, `/items/<pk>/reject/`
  - `/items/<pk>/claim/`, `/items/<pk>/claim/reject/`, `/items/<pk>/returned/`
  - `/review/` (review queue), `/my/posts/`, `/my/claims/`, `/notices/<pk>/dismiss/`
  - `/accounts/signup/`, `/accounts/login/`, `/accounts/logout/`
  - `/accounts/<pk>/report/`, `/accounts/reports/`, `/accounts/reports/<pk>/`, `/accounts/invites/`
- **UI**: Layout D: dark left side menu (Post an item, Browse, My posts with badge; Faculty section: Review queue; Admin section: Reports, Invite codes; sections shown by role), turns into a top bar on small screens. Bootstrap classes set on widgets in form definitions; no form library.
- **Testing**: Tests in each app's test package; shared conftest fixtures (student, faculty, admin, suspended student, item helper with status/owner); autouse fixture redirects media to a temp dir. Workflow rules tested via Item model methods; decorators, access and wiring via the Django test client.
- **Process**: Each phase follows the implement workflow: TDD, full test suite, Ruff format + lint, manual browser check, PROMPTS.md update, commit and push.

---

## Phase 1: Project skeleton and custom User

**User stories**: 19, 22, 21 (shell only)

### What to build

A runnable Django project managed by uv, with Ruff and pytest configured, the `accounts` and `items` apps created, and the custom User model in place before the first migration. `createsuperuser` produces an ADMIN-role user. A base template renders the Layout D shell (side menu, content area) with a placeholder Browse page at `/`. README has copy-paste setup steps, including resetting a password from the terminal. PROMPTS.md exists with an initial example entry. `.gitignore` covers the venv, SQLite DB, media and caches.

### Acceptance criteria

- [ ] `uv sync`, `migrate`, `runserver` work from a fresh clone following the README
- [ ] The project's user model is the custom User; the first migration includes `role` and `suspended_until`
- [ ] `createsuperuser` creates a user with role ADMIN plus staff/superuser flags (tested)
- [ ] `is_suspended` is true only when `suspended_until` is in the future (tested)
- [ ] `/` renders the Layout D shell; it collapses to a top bar on small screens
- [ ] `pytest` runs green; `ruff format` and `ruff check` are clean
- [ ] PROMPTS.md exists with an example entry; README documents setup, test commands and terminal password reset

---

## Phase 2: Student signup, login and logout

**User stories**: 14, 15, 18

### What to build

Signup with username and password (built-in user creation form adapted to the custom User) creates a Student account and logs the user in. Built-in login and logout views. The side menu reflects logged-in vs logged-out state. Login-required actions redirect visitors to the login page with a clear prompt.

### Acceptance criteria

- [ ] Signing up creates a STUDENT user; no email field is present
- [ ] Users can log in and log out (logout is POST)
- [ ] Side menu shows Log in / Sign up when anonymous and username + Log out when authenticated
- [ ] A login-required page redirects anonymous users to login with a `next` parameter (tested)

---

## Phase 3: Admin invite codes and Faculty signup

**User stories**: 16, 17, 20, 21

### What to build

An Admin-only invite-codes page where the Admin generates one-time codes (secure random) and sees each code's status, who used it and when. The signup form gains an optional invite-code field: blank means Student, a valid unused code means Faculty and marks the code used, and an invalid or used code shows a form error and creates no account. The role-required decorator is introduced here, and the side menu shows the Admin section only to Admins.

### Acceptance criteria

- [ ] Only Admins can view `/accounts/invites/` and generate codes; others get refused (tested)
- [ ] Generated codes are unique; the list shows unused/used, used_by and used_at
- [ ] Signup with a valid code creates a FACULTY user and marks the code used (tested)
- [ ] Signup with a wrong or already-used code shows an error and creates no user (tested)
- [ ] The Admin section of the side menu appears only for Admins

---

## Phase 4: Create a post (Pending, visible to owner)

**User stories**: 23, 24, 25, 26, 27, 28, 50

### What to build

Logged-in users create Lost or Found posts with title, description, location, date (date picker), optional photo and optional tags. The fixed tags come from a data migration. New posts are PENDING. The detail page shows photo, description, location, date and categories, and returns 404 for Pending items to anyone but the owner, Faculty and Admin. My posts lists the user's posts, including pending ones, with their status.

### Acceptance criteria

- [ ] Tag data migration creates the six fixed tags (present in the test DB)
- [ ] Creating a post through the form results in a PENDING item owned by the user (tested)
- [ ] Future dates and impossible dates are rejected with a clear message (tested)
- [ ] Photos over 5 MB or non-image files are rejected with a clear message (tested)
- [ ] Pending detail page: 404 for anonymous users and other Students; visible to owner, Faculty and Admin (tested)
- [ ] `/my/posts/` lists the user's own posts including PENDING ones
- [ ] Anonymous users clicking "Post an item" are sent to log in
- [ ] Uploaded photos display in development via the standard media setup

---

## Phase 5: Moderation: review queue, approve and reject

**User stories**: 1, 12, 34, 46, 47, 48, 49

### What to build

A review queue at `/review/` for Faculty and Admin listing pending posts. Moderators can approve a post (PENDING → OPEN) or reject it with a required reason. Rejecting deletes the item (and its claims) and creates a RejectionNotice for the poster. Nobody can approve or reject their own post. On the detail page, a moderator viewing a Pending item they don't own sees Approve and Reject-with-reason controls. A simple public listing at `/` shows Open items (no filters yet), and approved items have a public detail page. My posts shows undismissed rejection notices with the reason and a Dismiss action. The Faculty section of the side menu shows only to Faculty and Admin.

### Acceptance criteria

- [ ] Only Faculty/Admin can see the queue and approve/reject (decorator tested via client)
- [ ] Approve moves PENDING → OPEN; approving a non-pending item is refused (model tested)
- [ ] Reject requires a reason, deletes the item and its claims, and creates a RejectionNotice (model tested)
- [ ] Faculty and Admin cannot approve or reject their own posts (model tested)
- [ ] Approved items appear on `/` and their detail page is public; pending items never appear on `/`
- [ ] The poster sees the rejection notice with reason on My posts and can dismiss it (POST)
- [ ] Faculty side-menu section shown only to Faculty/Admin

---

## Phase 6: Listing search, filter, sort and pagination with HTMX

**User stories**: 2, 3, 4, 5, 6, 7, 8, 9, 10, 11

### What to build

The listing becomes the full filter experience from the UI prototype: a filter panel card (search, type, category checkboxes, location, status, clear) next to a responsive photo-card grid with a sort dropdown and pagination. All controls are GET params on a normal form so it works without HTMX. With HTMX, the form triggers on change and on typing with a short delay, swaps only the results partial (list + pagination) and pushes the URL.

### Acceptance criteria

- [ ] Default status filter is Open; options Open, Claimed, Returned, All; PENDING is never shown (tested)
- [ ] Search is case-insensitive whole-phrase "contains" on title and description, plus location label matches (e.g. "library") (tested)
- [ ] Type filter, single location filter, and multi-tag OR filter (no duplicates) work (tested)
- [ ] Sort: Recently posted (default), Oldest posted, Date lost/found (created time tiebreak), Title A–Z; unknown values fall back to default (tested)
- [ ] 12 per page; pagination links keep all filters, including repeated tag values (tested)
- [ ] HTMX requests return only the results partial; normal requests return the full page (tested)
- [ ] Refresh, Back/Forward and bookmarks restore the filtered view

---

## Phase 7: Claim workflow, My claims and the nav badge

**User stories**: 13, 35, 36, 37, 38, 39, 40, 41, 42, 43, 44, 45

### What to build

On an Open item, a logged-in non-owner sees a claim form with a required private note and type-appropriate wording ("This is mine" on Found, "I found this" on Lost). Claiming creates an ACTIVE claim and sets the item to CLAIMED. The owner's panel on the detail page shows the active claim and its note with Mark returned (claim ACCEPTED, item RETURNED) and Reject claim (claim REJECTED, item back to OPEN). A rejected claimant can't claim that item again. The Admin can mark returned or reject claims on any post. Publicly, claimed items show only a "Claimed" badge, and claim notes are visible only to the poster and the Admin. `/my/claims/` lists the user's claims with status (Active, Rejected, Accepted). A context processor provides the "My posts (N)" badge on every page: the user's items with an active claim plus their undismissed rejection notices. My posts lists claims needing action.

### Acceptance criteria

- [ ] Claim rules (model tested): non-owner only, OPEN only, note required, no second active claim, refused after a prior REJECTED claim on that item
- [ ] Mark returned and Reject claim work for owner and Admin and are refused for others (model + client tested)
- [ ] Button wording matches item type
- [ ] Claim note shown only to poster and Admin; others (including anonymous) see only the "Claimed" badge with no claimant identity (tested)
- [ ] `/my/claims/` lists claims with correct statuses
- [ ] Badge count = items with active claim + undismissed rejection notices, shown on every page for logged-in users (tested)
- [ ] Anonymous users trying to claim are sent to log in

---

## Phase 8: Edit and delete posts

**User stories**: 29, 30, 31, 32, 33

### What to build

Owners can edit their posts while PENDING or OPEN using the same form as create. Editing an OPEN post sends it back to PENDING for re-review. CLAIMED and RETURNED posts are locked from editing. Owners can delete their posts except while CLAIMED (they must first mark returned or reject the claim). The Admin can always delete. Claims cascade on delete. The owner panel shows Edit and Delete only when allowed.

### Acceptance criteria

- [ ] Edit allowed only for owner and only in PENDING/OPEN (model tested)
- [ ] Editing an OPEN item sets it to PENDING and removes it from the public listing (tested)
- [ ] Owner delete refused while CLAIMED; allowed otherwise; Admin can always delete (model tested)
- [ ] Deleting an item deletes its claims (tested)
- [ ] Edit and delete are login-required; delete is POST-only
- [ ] Owner panel hides Edit/Delete when not permitted

---

## Phase 9: Reports, suspension and enforcement

**User stories**: 51, 52, 53, 54, 55, 56, 57, 58, 59, 60

### What to build

Logged-in users can report another account (from "Report this poster" on item detail) with a required reason, and can't report themselves. The Admin sees a reported-accounts list styled like the review queue at `/accounts/reports/` and reviews each report individually: dismiss, or suspend for 1 day, 7 days, 30 days or permanently (stored as roughly 100 years ahead). A new suspension only replaces the end time if it ends later, and the Admin can't suspend themselves. Suspensions lapse automatically by time comparison. The not-suspended decorator blocks create post, edit post, claim, report account, approve and reject post. Suspended users can still log in, browse, view and delete their own posts, mark returned and reject claims on their posts.

### Acceptance criteria

- [ ] Report requires a reason; self-report refused; duplicates allowed as separate records (tested)
- [ ] Only the Admin can view and review reports (tested)
- [ ] Dismiss and each suspension duration set the report outcome and `suspended_until` correctly (tested)
- [ ] A shorter new suspension never shortens an existing one (tested)
- [ ] The Admin cannot suspend themselves (tested)
- [ ] A suspension whose end time has passed no longer blocks the user (tested)
- [ ] **Required test**: a logged-in suspended user submitting the real create form is refused and no item is created
- [ ] Suspended users are blocked from edit, claim, report, approve and reject (tested via client)
- [ ] Suspended users can still delete own posts, mark returned and reject claims on own posts (tested)

---

## Phase 10: Demo seed command and final README

**User stories**: 61, 62, 63

### What to build

A demo seed management command that creates demo Students and Faculty with a known demo password, about 20 items across all statuses and locations, active and rejected claims, a rejection notice, a pending report and an unused invite code. Everything is built through the Item model methods so no impossible states appear. It's safe to run more than once and refuses to run when DEBUG is off. The README gets final grader instructions (setup, createsuperuser, seed, run, test) and the demo credentials.

### Acceptance criteria

- [ ] Running the seed command on a fresh DB produces items in PENDING, OPEN, CLAIMED and RETURNED across all locations
- [ ] Seed data includes active and rejected claims, a rejection notice, a pending report and an unused invite code
- [ ] Running it twice doesn't duplicate data or error (tested)
- [ ] Refuses to run with DEBUG off (tested)
- [ ] README walks a grader from clone to a running, seeded app and a green test run
- [ ] Full suite green, Ruff clean, PROMPTS.md up to date
