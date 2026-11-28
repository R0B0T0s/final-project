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
