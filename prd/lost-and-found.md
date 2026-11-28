# PRD: Campus Lost and Found

## Problem Statement

Students and faculty regularly lose and find things on campus: laptops, chargers, wallets, keys, umbrellas, backpacks, ID cards. Right now there is no single, reliable place to say "I lost this" or "I found this." Items sit in random offices, posts get scattered across group chats, and the real owner rarely finds out their item has been turned in. People who find something have no easy way to reach the owner, and people who lose something don't know where to look.

Any shared board also needs basic safety. Fake or junk posts should never reach the public, someone shouldn't be able to falsely claim another person's item and lock it up, and bad actors need to be removable without staff stepping in manually on every listing.

## Solution

A campus Lost and Found web application where:

- Anyone can **browse** approved listings without logging in, and quickly narrow them down by searching, filtering (Lost/Found, category, campus location, status), sorting and paging, all without full page reloads.
- Logged-in users can **post** Lost or Found items with a description, location, date, optional photo and optional category tags.
- **Faculty moderate** every new or edited post before it becomes public, and a rejected poster is told why.
- Anyone logged in can **claim** an item ("This is mine" on a Found post, "I found this" on a Lost post) by leaving a private note that proves ownership and says how to reach them. The poster accepts the claim (Mark returned) or rejects it, and a rejected claimant can't try the same item again.
- Users can **report** other accounts. The **Admin** reviews each report and can dismiss it or suspend the account for 1, 7 or 30 days, or permanently. Suspended users can't add or change anything, but can still settle their existing posts.
- Roles are simple: anyone can sign up as a Student, Faculty sign up with a one-time invite code from the Admin, and the single Admin is created from the terminal.

## User Stories

### Browsing (anyone, including visitors who aren't logged in)

1. As a visitor, I want to browse Lost and Found listings without logging in, so that I can check for my item quickly.
2. As a visitor, I want the listing to show only Open items by default, so that I see things I can still act on rather than items already resolved.
3. As a visitor, I want to search by free text that matches title, description and location, so that typing "wallet" or "library" finds relevant items.
4. As a visitor, I want to filter by type (Lost or Found), so that I only see the kind of post I care about.
5. As a visitor, I want to tick one or more categories and see items matching any of them, so that I can look across related categories at once (e.g., Wallet or Keys).
6. As a visitor, I want to filter by campus location from a fixed list (Library, Cafeteria, Student Center, Dorms, Gym, Classroom Building, Parking, Other), so that I can retrace my steps.
7. As a visitor, I want to filter by status (Open, Claimed, Returned or All), so that I can also see items in progress or already resolved.
8. As a visitor, I want to sort by Recently posted, Oldest posted, Date lost/found, or Title A–Z, so that I can scan the list the way that suits me.
9. As a visitor, I want results paginated at 12 per page, so that the page stays usable as listings grow.
10. As a visitor, I want search, filters, sort and paging to update the results without a full page reload, so that browsing feels fast.
11. As a visitor, I want the current filters reflected in the page address, so that refresh, Back and bookmarks keep my search.
12. As a visitor, I want to open an item's detail page to see its photo, description, location, date and categories, so that I can tell whether it's mine.
13. As a visitor, I want to see a "Claimed" badge on claimed items without seeing who claimed them, so that I know the item's status while claimants' privacy is respected.
14. As a visitor, I want to be told to log in when I try to post, claim or report, so that I understand those actions need an account.

### Accounts and roles

15. As a new user, I want to sign up with a username and password, so that I get a Student account.
16. As a faculty member, I want to enter a one-time invite code during signup, so that my account is created with the Faculty role.
17. As a faculty member, I want a clear error if my invite code is wrong or already used, so that I know to ask the Admin for a new one.
18. As a user, I want to log in and out, so that my actions are tied to my account.
19. As the Admin, I want my account created from the terminal with the Admin role automatically, so that the role and Django's superuser status always agree.
20. As the Admin, I want to generate invite codes and see which have been used and by whom, so that I control who becomes Faculty.
21. As a user, I want the side navigation to show only the sections my role can use (Faculty review queue; Admin reports and invite codes), so that the interface isn't cluttered with things I can't do.
22. As a user who forgot my password, I want to ask the Admin to reset it from the terminal, so that I can get back into my account.

### Posting and managing my posts

23. As a logged-in user, I want to create a Lost or Found post with title, description, location, date, optional photo and optional category tags, so that others can find or return my item.
24. As a poster, I want dates in the future rejected, and impossible dates rejected, so that listings have trustworthy dates.
25. As a poster, I want a date picker on the form, so that entering the date is easy.
26. As a poster, I want photos over 5 MB or non-image files rejected with a clear message, so that I know what to upload instead.
27. As a poster, I want my new post to wait for review before it goes public, so that the board stays free of junk.
28. As a poster, I want to see my own pending posts on My posts and on their detail pages, so that I know they were submitted.
29. As a poster, I want to edit my post while it is Pending or Open, so that I can fix mistakes.
30. As a poster, I want an edit to an already-approved post to send it back to Pending review, so that edited content is re-checked.
31. As a claimant, I want a post to be locked from editing once it is Claimed or Returned, so that the poster can't change what I claimed.
32. As a poster, I want to delete my own post, so that I can remove items I no longer need listed.
33. As a claimant, I want the poster to be prevented from deleting a post while my claim is active, so that my claim doesn't vanish silently. The poster must first mark it returned or reject the claim.
34. As a poster, I want to see a notice with the reason when my post is rejected, and be able to dismiss it, so that I understand what to fix.

### Claims

35. As a logged-in user, I want to claim an Open item with a "This is mine" button on Found posts and "I found this" on Lost posts, so that the wording fits the situation.
36. As a claimant, I want to write a required private note (identifying details and how to reach me), so that the poster can verify my claim and arrange a handoff.
37. As a claimant, I want my note visible only to the poster and the Admin, so that my contact details aren't public.
38. As a user, I want to be prevented from claiming my own post, claiming a non-Open item, or claiming an item that already has an active claim, so that claims stay meaningful.
39. As a poster, I want to see the active claim and its note on my post, so that I can judge whether it's genuine.
40. As a poster, I want to mark a claimed item as Returned after the handoff, so that the listing shows it's resolved.
41. As a poster, I want to reject a false claim and put the item back to Open, so that the real owner can still claim it.
42. As a poster, I want someone whose claim I rejected to be blocked from claiming the same item again, so that a bad actor can't keep an item locked.
43. As the Admin, I want to be able to reject claims and mark items returned on any post, so that I can resolve stuck situations.
44. As a claimant, I want a My claims section listing my claims and their status (Active, Rejected, Accepted), so that I can follow up.
45. As a poster, I want a badge in the navigation ("My posts (N)") counting my items with an active claim plus my undismissed rejection notices, so that I notice things that need my attention on any page.

### Moderation (Faculty and Admin)

46. As a faculty member, I want a review queue of pending posts, so that I can approve or reject new and edited posts.
47. As a faculty member, I want to approve a pending post so that it becomes Open and publicly visible.
48. As a faculty member, I want to reject a pending post with a required reason, so that junk is removed and the poster is told why.
49. As a faculty member, I want my own posts to go through review by someone else, and to be unable to approve or reject them myself, so that moderation is fair.
50. As a visitor, I want pending posts to be completely hidden from me (not listed, and their detail page returns "not found"), so that unreviewed content never appears publicly.

### Reports and suspension

51. As a logged-in user, I want to report another account with a required reason, so that the Admin can deal with bad behavior.
52. As a user, I want to be prevented from reporting myself, so that the report list stays meaningful.
53. As the Admin, I want a list of reported accounts that looks like the review queue, so that I can work through reports.
54. As the Admin, I want to review each report and either dismiss it or suspend the reported user for 1 day, 7 days, 30 days, or permanently, so that the response fits the offense.
55. As the Admin, I want a new suspension never to shorten an existing one, so that reviewing a second report can't accidentally cut a ban short.
56. As the Admin, I want to be prevented from suspending myself, so that someone is always able to review reports.
57. As the Admin, I want suspensions to end automatically when their time runs out, so that I don't have to lift them manually.
58. As a community member, I want suspended users blocked from creating posts, editing posts, claiming items, reporting accounts, and approving or rejecting posts, so that a suspended account can't add or change content.
59. As a suspended user, I want to still log in, browse, delete my own posts, mark my items returned, and reject claims on my posts, so that I can settle what I already posted.

### Developer, grader and demo

60. As the developer, I want automated tests proving suspended users cannot create posts (through the real create page), so that the key safety requirement is verified.
61. As the developer, I want the workflow rules covered by fast, focused tests, so that I can practice TDD and refactor safely.
62. As a grader, I want clear setup instructions and a single command to load demo data, so that I can run and evaluate the app quickly.
63. As the developer, I want demo data created through the same rules as real use, so that the demo never shows impossible states.

## Implementation Decisions

### Stack and tooling
- Python with Django 5.2 (LTS), SQLite for development, Django Templates with HTMX, Bootstrap 5 and HTMX loaded from a CDN in the base template.
- `uv` manages the Python version (3.12+), the virtual environment, dependencies and the lock file. Ruff handles both formatting and linting. Tests run with pytest and pytest-django.
- `django-htmx` provides request detection for partial rendering.
- Pillow is required for image validation.
- The time zone is set to the campus's local zone. "Today" comparisons use Django's timezone-aware local date, and "now" comparisons use timezone-aware now.
- Git ignores the virtual environment, the SQLite database, uploaded media and caches. The README contains copy-paste setup steps (install uv, sync, migrate, createsuperuser, seed demo data, run server, run tests).

### App structure
- **accounts** app: the custom User model, InviteCode, AccountReport; signup, login/logout, report an account, the Admin's reports page and invite-codes page; the reusable permission decorators (role required, not suspended).
- **items** app: Item, Tag, Claim, RejectionNotice; the public listing with search, filter, sort and pagination; item detail; create, edit and delete; claim actions; the Faculty review queue; My posts / My claims; the navigation-badge context processor; the demo seed command.
- `items` depends on `accounts`, never the reverse. Other code refers to the user model through Django's configurable user-model setting rather than importing it directly.

### Models
- **User** (custom, extends Django's abstract user; configured as the project's user model before the first migration):
  - `role`: choices STUDENT, FACULTY, ADMIN; default STUDENT. This is the single source of truth for app permissions.
  - `suspended_until`: nullable datetime. Null means not suspended.
  - An `is_suspended` property is true when `suspended_until` is set and in the future.
  - A custom manager makes superuser creation set role ADMIN (along with staff/superuser flags). Superuser status only governs access to Django's admin site.
- **InviteCode**: unique random code (generated with a cryptographically secure token), created_by (Admin), created_at, used_by (nullable user), used_at (nullable). One-time use, no expiry.
- **AccountReport**: reporter, reported user, required reason text, created_at, review status (pending / dismissed / suspended) and outcome details. Each report is its own record; duplicates are allowed.
- **Item**:
  - `type`: LOST or FOUND.
  - `title`, `description`.
  - `location`: fixed choices (Library, Cafeteria, Student Center, Dorms, Gym, Classroom Building, Parking, Other).
  - `date` (when lost/found): validated, not in the future.
  - `photo`: optional image, uploaded under an items folder, max 5 MB.
  - `status`: single field with PENDING, OPEN, CLAIMED, RETURNED. There is no separate approval field and no Closed or Rejected status.
  - `owner`: foreign key to User. `created_at`: set automatically.
  - `tags`: many-to-many to Tag, optional (zero or more).
- **Tag**: name. The fixed set (Electronics, Bags, Keys, Clothing, Wallet, Other) is inserted by a data migration so it exists in every environment, including the test database.
- **Claim**: item, claimant, required private message, created_at, status (ACTIVE, REJECTED, ACCEPTED). At most one ACTIVE claim per item. Rejected claims are kept. Claims are deleted along with their item (cascade).
- **RejectionNotice**: recipient (the poster), the rejected item's title, the reason, who rejected it, date, and a dismissed flag.

### Item lifecycle rules (enforced in Item model methods)
- Item model methods (create flow, edit, approve, reject, claim, reject claim, mark returned, delete) check state, ownership and workflow rules, then either perform the change or raise a validation error with a user-friendly message. Views stay thin: call the method, show a message, redirect.
- New post → PENDING.
- Approve (Faculty/Admin, not the owner): PENDING → OPEN.
- Reject (Faculty/Admin, not the owner, reason required): the item and its claims are deleted, and a RejectionNotice is created for the poster.
- Edit (owner only): allowed only while PENDING or OPEN. Editing an OPEN item sets it back to PENDING.
- Claim (any logged-in non-owner): only on OPEN items, note required, refused if the user has a prior REJECTED claim on that item. It creates an ACTIVE claim and sets the item to CLAIMED.
- Reject claim (owner or Admin): ACTIVE → REJECTED, item CLAIMED → OPEN.
- Mark returned (owner or Admin): ACTIVE → ACCEPTED, item CLAIMED → RETURNED.
- Delete (owner or Admin): the owner is refused while the item is CLAIMED. The Admin can always delete. Claims cascade.
- Nobody approves or rejects their own post; this applies to Faculty and Admin alike.

### Permissions and suspension (enforced in view decorators)
- Login is required for every create, edit, delete, claim, report and moderation action. Anonymous posting is not allowed.
- A role decorator restricts the review queue and approve/reject to Faculty and Admin, and restricts reports review and invite codes to Admin.
- A not-suspended decorator blocks: create post, edit post, claim, report account, approve post, reject post.
- Suspended users may still: log in, browse, view their own posts, delete their own posts, mark their items returned, and reject claims on their posts.
- Every data-changing action is POST-only with CSRF protection.

### Reports and suspension behavior
- Reporting requires a reason. Users can't report themselves.
- The Admin reviews each report individually: dismiss, or suspend for 1 day, 7 days, 30 days, or permanently (from a fixed dropdown). Permanent is stored as a date roughly 100 years ahead so a single check covers all durations.
- A new suspension only replaces the existing end time if it ends later (it never shortens a suspension).
- The Admin can't suspend themselves.
- Suspensions lift automatically when the end time passes; no background job is needed.

### Signup and authentication
- Django's built-in authentication: username and password, using the built-in user creation form (adapted to the custom user and an optional invite-code field) and the built-in login/logout views.
- Signup with a blank invite code creates a Student account. A valid unused code creates a Faculty account and marks the code used (who and when). An invalid or used code shows a form error and creates no account.
- No email field and no password-reset flow. The Admin resets passwords from the terminal.

### Listing, search, filter, sort and pagination
- One listing view and URL. All controls are GET parameters on a normal GET form, so the page works without HTMX. On HTMX requests the view returns only the results partial (list plus pagination). Otherwise it returns the full page, which includes the same partial.
- The filter form triggers on change, and on typing with a short delay. It pushes the URL so filters persist on refresh and back/forward.
- Public listing shows OPEN, CLAIMED and RETURNED items only (never PENDING). The default status filter is Open; options are Open, Claimed, Returned, All.
- Search: case-insensitive "contains" match of the whole phrase against title and description, plus matching the text against location *labels* and including items whose location code matches. Tags aren't searched.
- Tag filter: multiple checkboxes, matching items with any selected tag (OR), de-duplicated.
- Sort: a fixed mapping — Recently posted (default, newest created first), Oldest posted, Date lost/found (newest date first, created time as tiebreak), Title A–Z. Unknown values fall back to the default.
- Pagination: Django's paginator, 12 per page. Pagination links keep all current filters (including repeated tag values) and only change the page.
- Claimant identity is never shown publicly; only a "Claimed" status badge.

### Item detail page
- One detail page per item, with each action POSTing to its own URL and redirecting back with a flash message.
- Content varies by viewer through partial templates:
  - Logged-in non-owner on an Open item: the claim form (required note, type-appropriate button wording).
  - Owner: their panel with the active claim and note, Mark returned, Reject claim, Edit, Delete (subject to the rules above).
  - Faculty/Admin on a Pending item they don't own: Approve, and Reject with reason.
  - Logged-in users: Report this poster.
- Pending items return 404 to everyone except the owner, Faculty and Admins.
- Claim notes are visible only to the poster and the Admin.

### Notifications (in-app only)
- A context processor provides, on every page, a count for logged-in users: their items with an active claim plus their undismissed rejection notices. It is shown as a badge on "My posts".
- The My posts page lists the user's posts (including pending ones), claims needing action, and rejection notices with a Dismiss action. A My claims section lists the user's claims and their statuses.
- No read/unread notification model.

### Pages and UI convention
- Your own pages for every workflow: listing, item detail, create/edit form, My posts / My claims, Faculty review queue, Admin reported accounts, Admin invite codes, signup, login.
- Django's built-in admin site stays registered as a superuser-only debugging tool and isn't part of the app's workflows (it bypasses business rules).
- Layout convention (chosen from the UI prototype, "Layout D"): a dark left side menu (Post an item button, Browse, My posts with badge; a Faculty section with Review queue; an Admin section with Reports and Invite codes, each shown only to the matching role) beside the content area. The listing uses a filter panel card (search, type, category checkboxes, location, status, clear) next to a responsive photo-card grid with a sort dropdown and pagination. On small screens the side menu becomes a top bar.
- Bootstrap classes are applied to form widgets directly in form definitions; no form-rendering library.

### Views
- Function-based views throughout, with small reusable decorators for role and suspension checks plus Django's login-required and POST-only decorators.

### Photos and media
- One optional photo per item, validated as a real image by Django/Pillow, plus a 5 MB maximum size validator.
- Old files aren't deleted when posts are deleted or photos replaced (accepted for this project).
- Media is served in development using Django's standard development setup.

### Testing
- pytest with pytest-django. Tests live in each app's test package; a pytest configuration sets the settings module.
- Test data comes from plain pytest fixtures and small helper functions in shared conftest files (e.g., student, faculty, admin, suspended student, an item helper that accepts status and owner).
- An autouse fixture redirects media storage to a temporary directory for every test.
- Workflow rules are tested directly through the Item model methods. Decorators, access rules (including the Pending 404 and claim-note privacy) and wiring are tested through the Django test client.
- The required "suspended users cannot post" test is a full view test: log in as a suspended user, submit the create form, and assert it is refused and no item was created.
- Tags exist in the test database automatically through the data migration.

### Demo data
- A demo seed management command creates demo Students and Faculty with a known demo password, around 20 items across all statuses and locations, active and rejected claims, a rejection notice, a pending report, and an unused invite code. It builds everything through the Item model methods, is safe to run more than once, and refuses to run when debug mode is off. The Admin is still created via createsuperuser.

### Process
- Work proceeds phase by phase using the project's implement workflow: TDD per phase, then test suite, formatter and linter, then manual browser verification, then a PROMPTS.md update, commit and push. PROMPTS.md must be created with an initial example entry before the first phase.

## Out of Scope

- Real-time messaging, chat, or notifications between users (including email notifications). In-app badge and claim notes only.
- AI-based image similarity search.
- GPS or live location tracking; locations come from a fixed list only.
- Complex multi-step dispute resolution beyond Claim → Reject claim / Mark returned.
- Multiple simultaneous claims on one item, or choosing between competing claimants.
- A Closed status, a rejected-posts archive, or soft deletion.
- Editing a post after it has been claimed.
- Multiple photos per item; automatic cleanup of orphaned media files.
- User-created tags or user-defined locations; a Location model.
- Free-form or custom suspension durations; invite-code expiry.
- Email addresses on accounts, email login, and self-service password reset.
- Read/unread notification tracking.
- Using Django's built-in admin site as part of any app workflow.
- Word-by-word (tokenized) search and searching by tag name.
- Production deployment.

## Further Notes

- **Prototypes:** two throwaway prototypes in the `prototypes/` directory capture validated decisions and are useful references during implementation. Neither is production code.
  - The item-lifecycle prototype is an interactive model of the post, claim, moderation and suspension rules, with guided walkthroughs (happy path, lost item, false claim, editing, deleting, moderators, rejection, suspension, suspended moderator, permanent ban). Its walkthroughs map closely to the test cases to write.
  - The UI listing prototype shows the chosen Layout D (and alternatives A–C) with the real filter, sort and pagination behavior.
- **Order dependency:** the custom User model and the user-model setting must be in place before the first migration is ever run.
- **Known trade-offs accepted:** untagged posts only appear when no tag filter is applied; a claimant rejected by mistake cannot re-claim that item; duplicate reports are allowed and reviewed individually; leftover photo files remain on disk.
- **Grading alignment:** the success criteria from the original project brief (roles, posting with photo and tags, Faculty approval, search/filter/sort/pagination, the Open → Claimed → Returned workflow, reporting and suspension, the automated blocked-account test, TDD and git history with PROMPTS.md) are all covered by the stories above.
