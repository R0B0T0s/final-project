# PROMPTS.md

A log of the AI prompts used to build this project, newest last. Each entry records
the prompt, what the AI produced, and what I checked or changed.

## Entry format

```
## <number>. <short title> (<YYYY-MM-DD>)

**Prompt:**
> The exact prompt I gave the AI.

**Result:** What the AI produced (files, features, decisions).

**My review:** What I verified (tests, browser checks) and anything I changed or rejected.
```

---

## 0. Example entry (2026-11-28)

**Prompt:**
> Explain what a custom Django user model is and why it must be set before the first migration.

**Result:** An explanation that `AUTH_USER_MODEL` is baked into the initial migrations of
`auth`-related tables, so switching later requires rebuilding the database.

**My review:** Confirmed against the Django docs; used this to order Phase 1 so the custom
User exists before `migrate` is ever run.

## 1. Phase 1: project skeleton and custom User (2026-11-28)

**Prompt:**
> /implement @prd/lost-and-found.md @plans/lost-and-found.md Implement phase 1

**Result:** A uv-managed Django 5.2 project (`config`, `accounts`, `items`) with Ruff and
pytest-django configured. A custom `User` model with `role` (Student/Faculty/Admin) and
`suspended_until`, set as `AUTH_USER_MODEL` before the first migration. A custom manager
makes every superuser role ADMIN, and `is_suspended` is true only while `suspended_until`
is in the future (both built test-first). Layout D base template (dark side menu that
becomes a top bar on small screens, role-based sections) with a placeholder Browse page,
media settings, an autouse fixture keeping test uploads in a temp dir, README setup
steps and this file.

**My review:** Approved the two TDD behaviors and each RED test before implementation.
The AI found that `createsuperuser` asked for an email, so `REQUIRED_FIELDS` was
emptied (accounts don't use email). Verified in the browser: Browse page shell, mobile
top bar, Admin role on the superuser, role-based menu sections and terminal password
reset.

## 2. Phase 2: Student signup, login and logout (2026-11-28)

**Prompt:**
> /implement @prd/lost-and-found.md @plans/lost-and-found.md Implement phase 2

**Result:** An `accounts` URL namespace with a signup page (Django's `UserCreationForm`
adapted to the custom User, username + password only) that creates a Student, logs
them in and redirects to Browse with a welcome message. Built-in login and logout views
(logout is POST-only), `LOGIN_URL` / redirect settings, and a "Please log in to
continue." prompt when a visitor is redirected to login with `next`. A login-required
placeholder My posts page (`/my/posts/`) for Phase 4 to fill in. The side menu shows
Log in / Sign up for visitors and the username with a Log out button when signed in.
Three behaviors were built test-first (signup creates a logged-in Student with no email
field, the login redirect with prompt, the login-state side menu), plus normal tests
for login, logout, `next` redirects, GET logout being refused and mismatched passwords.

**My review:** Approved the three TDD behaviors and each RED test before implementation.
Verified in the browser: visitor menu, login prompt on `/my/posts/`, signup form fields
and error handling, Student role in the admin site, logout, redirect back to `next`
after login, and the mobile top bar.

## 3. Phase 3: Admin invite codes and Faculty signup (2026-11-28)

**Prompt:**
> /implement @prd/lost-and-found.md @plans/lost-and-found.md Implement phase 3

**Result:** An `InviteCode` model (unique code from `secrets.token_urlsafe`, created_by,
created_at, used_by, used_at; one-time, no expiry) with its migration and an admin-site
registration. A reusable `role_required(...)` decorator in `accounts/decorators.py`
(visitors go to login, other roles get 403) protecting the Admin-only
`/accounts/invites/` page, which lists codes as Unused/Used with who used them and when,
and generates new codes by POST. The signup form gained an optional invite-code field:
blank creates a Student, a valid unused code creates a Faculty account and marks the
code used in the same transaction, and a wrong or used code shows a form error and
creates no account. The side menu's Admin "Invite codes" link now points to the real
page. Three behaviors were built test-first (Admin-only access, valid code creates
Faculty and uses the code, wrong/used code refused), plus normal tests for code
uniqueness, the used/unused list, the signup field and the Admin-only menu link.

**My review:** Approved the three TDD behaviors and each RED test before implementation,
including returning 403 (not a redirect) for logged-in users without the right role.
Verified in the browser: generating codes, Faculty signup with a code, the code showing
as used by that user, used and made-up codes refused with no account created, blank code
still creating a Student, and 403 / login redirect for non-Admins and visitors.

## 4. Phase 4: Create a post (Pending, visible to owner) (2026-11-28)

**Prompt:**
> /implement @prd/lost-and-found.md @plans/lost-and-found.md Implement phase 4

**Result:** `Item` and `Tag` models in the `items` app (type, title, description, fixed
campus locations, date lost/found, optional photo under `items/`, status defaulting to
PENDING, owner, created_at, optional tags), with a data migration that inserts the six
fixed tags in every database, including the test one. A login-required create page
(`/items/new/`) with Lost/Found toggle buttons, a native date picker capped at today,
category checkboxes and photo upload; saving forces the owner and PENDING status and
redirects to the new detail page with a "waiting for review" message. Validation: dates
after today's campus-local date and impossible dates are refused, photos must be real
images (Pillow) and 5 MB or smaller. A detail page (`/items/<pk>/`) showing photo, type,
status badge, location, date, categories and description, with pending posts returning
404 to everyone except the owner, Faculty and the Admin (`Item.is_visible_to`). My posts
now lists the user's own posts, including pending ones, with status badges, and the
side menu's "Post an item" button links to the form. Shared conftest fixtures (student,
other student, faculty, admin, `make_item`) were added. Three behaviors were built
test-first (form creates a PENDING item owned by the user, future dates refused,
pending detail 404 rules), plus normal tests for impossible dates, photo type and size,
the tag migration, the login redirect, the date picker limit and My posts.

**My review:** Approved the three TDD behaviors and each RED test before implementation.
For the future-date test the AI had written the validator early, so it removed it to get
a genuine RED, then restored it. During browser checks I reported that picking an old
date (Aug 15, 1968) showed a "can't be in the future" message; the AI confirmed the
server accepts that date and found the always-visible help text under the date field
read like an error, so it was reworded to "The day you lost or found it." Verified in
the browser: login prompt for visitors, form fields and errors, creating a post with a
photo and tags, My posts, and 404 for visitors and other Students on a pending post
while the owner, Faculty and Admin can see it.

## 5. Phase 5: Moderation: review queue, approve and reject (2026-11-28)

**Prompt:**
> /implement @prd/lost-and-found.md @plans/lost-and-found.md Implement phase 5

**Result:** A `RejectionNotice` model (recipient, item title, reason, rejected_by,
created_at, dismissed) with its migration and an admin-site registration. `Item.approve()`
and `Item.reject()` model methods share one check: the reviewer must be Faculty or the
Admin, must not own the post, and the post must be PENDING. Approve sets it to OPEN;
reject requires a non-blank reason and, in one transaction, creates the notice and
deletes the item. A Faculty/Admin-only review queue (`/review/`, oldest first) with
Approve and Reject-with-reason controls (hidden on the moderator's own posts), the same
controls on a pending item's detail page for other moderators, and POST-only approve /
reject views that flash the model's error message and redirect (approve can return to a
safe `next` URL). The Browse page now lists Open items as photo cards. My posts shows
undismissed rejection notices with the reason and a POST Dismiss action limited to the
recipient. The Faculty "Review queue" link in the side menu points to the real page.
Three behaviors were built test-first (approve PENDING → OPEN and refuse non-pending,
reject needs a reason and deletes the item with a notice, no self-moderation for
Faculty or Admin), plus normal tests for the Student role check, pending-only reject,
queue and action access, POST-only actions, the `next` redirect, the detail-page and
queue controls, the public listing, notices and dismissal, and the menu link.

**My review:** Approved the three TDD behaviors and each RED test before implementation.
The AI noted that cascading claim deletion on reject can't be tested until the Claim
model exists (Phase 7), and chose not to show the moderator's username on the poster's
rejection notice. Verified in the browser: role-based menu link, 403 / login redirect on
the queue, approving from the queue and from the detail page, the item becoming public,
reject with blank and real reasons, the notice and Dismiss on My posts, and moderators
unable to review their own posts.

## 6. Phase 6: Listing search, filter, sort and pagination with HTMX (2026-11-28)

**Prompt:**
> /implement @prd/lost-and-found.md @plans/lost-and-found.md Implement phase 6

**Result:** A `ListingFilterForm` (search, type, category checkboxes by tag name,
location, status Open / Claimed / Returned / All, and sort) whose defaults are Open and
Recently posted. An invalid value for any field falls back to that field's default. A new
`items/listing.py` module builds the query: it always excludes PENDING. Search is a
case-insensitive whole-phrase match on title and description, and it also matches
location labels. Tags are OR-ed with `distinct()`. Sorting uses a fixed mapping (Recently
posted, Oldest posted, Date lost/found with a created-time tiebreak, Title A–Z ignoring
case). The Browse view paginates 12 per page. On HTMX requests it returns only a results
partial (count, card grid, pagination); normal requests and HTMX history restores get the
full Layout D page. The filter panel is a plain GET form that also works without
JavaScript. With HTMX it fires on change, and on typing after a 400 ms delay, swaps
`#results` and pushes the URL. Pagination links use Django's `{% querystring %}`, so they
keep every filter, including repeated tags. Back/Forward reloads from the server so the
filter controls always match the URL. Three behaviors were built test-first (search with
location-label matching, multi-tag OR without duplicates, pagination links keeping all
filters). Normal tests cover the status filter and its fallback, the type and location
filters, every sort option and the unknown-sort fallback, 12 per page with a bad page
number, the HTMX partial versus the full page, and the panel reflecting the current
filters.

**My review:** Approved the three TDD behaviors and each test before implementation. The
pagination test passed on its first run because the AI had already written the links
with `{% querystring %}` while building the paginator. To prove the test could fail, the
AI temporarily swapped in naive `?page=N` links, showed the assertion failure, then
restored the template. While adding the sort tests, the AI corrected one of its own
expected orders and changed the item dates so "Date lost/found" and "Recently posted"
produce different orders. Verified in the browser: default Open view, search (including
"library" location matches), each filter, category OR, all sorts, 12-per-page paging that
keeps filters, the URL updating, refresh/Back/bookmarks, Clear filters, and the
small-screen layout.

## 7. Phase 7: Claim workflow, My claims and the nav badge (2026-11-28)

**Prompt:**
> /implement @prd/lost-and-found.md @plans/lost-and-found.md Implement phase 7

**Result:** A `Claim` model (item, claimant, private message, created time, status
Active / Rejected / Accepted) that cascades with its item. A database constraint allows
at most one active claim per item. Three new `Item` methods hold the rules.
`claim(user, message)` refuses the owner, non-Open items, a blank note, and anyone whose
earlier claim on that item was rejected. A valid claim creates an Active claim and moves
the item to Claimed. `reject_claim` (claim Rejected, item back to Open) and
`mark_returned` (claim Accepted, item Returned) share one check: the user must be the
poster or the Admin, and the item must have an active claim. Three thin POST-only,
login-required views call these methods, flash the result and redirect to the item. The
detail page shows:
- a claim form whose wording fits the post ("This is mine" on Found, "I found this" on
  Lost), or a log-in link for visitors
- an owner/Admin panel with the claimant, the private note, Mark returned and Reject
  claim
- the claimant's own claim status
Everyone else sees only the Claimed badge. `/my/claims/` lists the user's claims with
their statuses, and My posts gained a "Claims waiting on you" section. A context
processor adds the "My posts (N)" badge to every page: items with an active claim plus
undismissed rejection notices. Three behaviors were built test-first (claim rules,
reject claim reopening the item and blocking that claimant, the badge count). Normal
tests cover Mark returned, Admin overrides, other users being refused, needing an active
claim, cascade delete, POST-only and login redirects, Pending items returning 404 for
claims, button wording, note privacy for visitors, students and Faculty, the claimant's
view, My claims, the needs-action list and the badge in the menu.

**My review:** Approved the three TDD behaviors and each test before implementation. In
each cycle the AI first added a stub so the test failed on an assertion (not on a missing
method), then wrote the real code. For the badge, the AI also added a small visitor test
that already passed against the stub and said so. Verified in the browser: the visitor
log-in prompt, type-appropriate button wording, blank-note refusal, claiming, privacy for
visitors, other students and Faculty, the owner panel and badge, reject claim (with the
re-claim block and a third user's claim), mark returned, Admin overrides, My claims
statuses, and the badge changing with rejection notices.

## 8. Phase 8: Edit and delete posts (2026-11-28)

**Prompt:**
> /implement @prd/lost-and-found.md @plans/lost-and-found.md Implement phase 8

**Result:** Two new `Item` rules. `edit(user, **changes)` lets only the owner edit, and
only while the post is Pending or Open. It applies each change through the model field
(so clearing a photo works), sets tags if given, and always puts the post back to
Pending, so an edited Open post leaves Browse until a moderator approves it again.
`delete_by(user)` always lets the Admin delete. It refuses anyone other than the owner,
and refuses the owner while the post is Claimed (they must mark it returned or reject
the claim first). Claims cascade with the item. `check_can_edit` and `check_can_delete`
hold the rules so views and templates can ask before acting. `/items/<pk>/edit/` is
login-required, reuses the create form with edit wording, and refuses non-owners and
locked posts on GET as well as POST. `/items/<pk>/delete/` is login-required and
POST-only, and redirects to My posts. A new owner-actions panel on the detail page shows
Edit and Delete only when allowed, "Delete (Admin)" for the Admin, and a short note
explaining why a claimed or returned post is locked. Three behaviors were built
test-first (the edit rules, the delete rules, and editing an Open post through the real
edit page taking it off Browse). Normal tests cover login redirects, delete being
POST-only, edit refusals for non-owners, claimed posts and hidden pending posts, the
delete view (including after rejecting a claim and Admin delete), and button visibility.

**My review:** Approved the three TDD behaviors and each test before implementation. In
each cycle the AI first added a stub (an empty model method, or a view that showed the
form without saving) so the test failed on an assertion, then wrote the real code.
Verified in the browser: editing pending and open posts (the open one returned to the
review queue and left Browse), Edit/Delete hidden while claimed, the edit URL refusing
claimed posts and non-owners, deleting after rejecting a claim, Delete without Edit on
returned posts, Admin delete of a claimed post, and the login redirect.

## 9. Phase 9: Reports, suspension and enforcement (2026-11-28)

**Prompt:**
> /implement @prd/lost-and-found.md @plans/lost-and-found.md Implement phase 9

**Result:** A new `AccountReport` model (reporter, reported, reason, status
Pending/Dismissed/Suspended, duration, reviewed_by, reviewed_at). `AccountReport.file`
requires a reason and refuses self-reports; duplicate reports are kept as separate
records. The Admin reviews each report on its own:
- `dismiss` records the outcome and leaves the user alone.
- `suspend` takes a fixed duration (1 day, 7 days, 30 days, or permanent, stored about
  100 years ahead) and only replaces `suspended_until` when the new end time is later,
  so a second report can never shorten a ban.
Both refuse non-Admins and reports that were already reviewed, and the Admin can't
suspend themselves. Suspensions lapse by time comparison, with no background job. A new
`not_suspended` decorator (which includes login-required) blocks create, edit, claim,
report, approve and reject. It flashes "Your account is suspended until …" (or
"permanently") and redirects to Browse. Delete, Mark returned and Reject claim stay
open to suspended users. The detail page gained a "Report this poster" link
(`/accounts/<pk>/report/`, a form with a required reason), and hides the claim form,
Edit, Report and moderation controls from suspended users. A banner on every page tells
a suspended user what they can and can't do. The Admin-only `/accounts/reports/` page is
styled like the review queue, with Dismiss and a Suspend duration dropdown per report
plus a "Recently reviewed" table, and the side menu's Reports link now points there.
Three behaviors were built test-first:
- the required test: a suspended user submitting the real create form is refused and no
  item is created
- suspending from a report sets the outcome and the right end time
- a shorter new suspension never shortens an existing one
Normal tests cover filing rules, duplicates, dismiss, every duration, longer
suspensions extending, Admin self-suspend, Admin-only and pending-only review, unknown
durations, expired suspensions, the report and review views (including access and
login redirects), the Reports menu link, each blocked action, and the actions suspended
users can still take.

**My review:** Approved the three TDD behaviors and each test before implementation. In
each cycle the AI first added the scaffolding (a fixture, then the model with an empty
`suspend` method) so the test failed on an assertion, then wrote only enough code to
pass. I agreed to the AI's suggestion that a suspended user is redirected to Browse with
a message rather than shown a 403 page. Verified in the browser: reporting (blank reason
refused, no link on my own post), Admin-only Reports page and link, suspending for 30
days and then 1 day without shortening the ban, the suspension banner, blocked
post/edit/claim/report, delete, mark returned and reject claim still working, a
suspended Faculty member unable to moderate, Dismiss-only for reports about the Admin,
the permanent wording, and an expired suspension no longer blocking.

## 10. Phase 10: Demo seed command and final README (2026-11-28)

**Prompt:**
> /implement @prd/lost-and-found.md @plans/lost-and-found.md Implement phase 10

**Result:** A `seed_demo` management command that creates four demo Students (alex,
bella, chris, dana) and two Faculty (prof_lee, prof_kim) with the password
`demo-pass-123`, plus 20 items across every status and campus location. Each item is
created as Pending and then moved to its final state only through the Item model methods
(`approve`, `claim`, `mark_returned`, `reject_claim`, `reject`), so the demo can't show
an impossible state. The data includes active, rejected and accepted claims, a
rejection notice, a pending report filed through `AccountReport.file` and an unused
invite code from the Admin. Posting times are spread out so sorting is visible. The
command:
- refuses to run with DEBUG off
- requires an existing Admin (created with `createsuperuser`)
- runs in one transaction
- does nothing on a second run if the demo users already exist
Two behaviors were built test-first:
- running the seed twice doesn't duplicate data or error
- the seed refuses to run when DEBUG is off and creates nothing
Normal tests cover full status/location/scenario coverage and the missing-Admin error.
The README gained the seed step, a demo-accounts table describing what each account
shows, and how to start over with a fresh database.

**My review:** Approved the two TDD behaviors and each RED test before implementation.
For the idempotency test, the AI first added an empty command and an "items were
created" assertion so the test failed on an assertion rather than passing trivially.
I agreed that a second run skips instead of wiping and rebuilding, and that the
command requires an Admin first. Verified in the browser: the seeded listing and
statuses, alex's My posts badge and rejection notice, claim notes for posters, My
claims statuses, the review queue (prof_kim unable to review their own post), the
Admin's pending report and unused invite code, and that re-running the seed changes
nothing.
