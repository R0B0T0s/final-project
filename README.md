# Campus Lost and Found

A Django web app where students and faculty post lost and found items, claim them, and
where Faculty moderate posts and the Admin handles reported accounts.

Stack: Python 3.12+, Django 5.2 LTS, SQLite, Django Templates + HTMX, Bootstrap 5,
pytest + pytest-django, Ruff, managed with [uv](https://docs.astral.sh/uv/).

## Setup

1. Install uv (once per machine):

   ```powershell
   # Windows (PowerShell)
   powershell -ExecutionPolicy ByPass -c "irm https://astral.sh/uv/install.ps1 | iex"
   ```

   ```bash
   # macOS / Linux
   curl -LsSf https://astral.sh/uv/install.sh | sh
   ```

2. Clone and install dependencies (uv creates `.venv` and installs from `uv.lock`):

   ```bash
   git clone https://github.com/R0B0T0s/final-project.git
   cd final-project
   uv sync
   ```

3. Create the database:

   ```bash
   uv run python manage.py migrate
   ```

4. Create the Admin account. Every superuser automatically gets the **Admin** role:

   ```bash
   uv run python manage.py createsuperuser
   ```

5. Load the demo data (needs the Admin from step 4; refuses to run with `DEBUG` off;
   safe to run again, since a second run does nothing):

   ```bash
   uv run python manage.py seed_demo
   ```

6. Run the development server and open <http://127.0.0.1:8000/>:

   ```bash
   uv run python manage.py runserver
   ```

## Demo accounts

After `seed_demo`, log in with any of these (password for all: `demo-pass-123`):

| Username   | Role    | Good for trying                                                  |
| ---------- | ------- | ---------------------------------------------------------------- |
| `alex`     | Student | My posts badge (two active claims + a rejection notice); reported once |
| `bella`    | Student | An active claim to settle; an Accepted claim on My claims       |
| `chris`    | Student | Active and Accepted claims on My claims; a pending post          |
| `dana`     | Student | A rejected claim on My claims; an active claim                   |
| `prof_lee` | Faculty | Review queue (approve/reject other people's pending posts)       |
| `prof_kim` | Faculty | Has a pending post of their own, which only `prof_lee` can review |

The demo data has about 20 items in every status (Pending, Open, Claimed, Returned)
and every campus location, active and rejected claims, a rejection notice, a pending
report (for the Admin's Reports page) and an unused invite code (on the Admin's
Invite codes page, for trying Faculty signup). Everything is created through the
app's own workflow rules.

To start over with a fresh database, delete `db.sqlite3` and repeat steps 3–5.

## Tests, formatting and linting

```bash
uv run pytest              # run the test suite
uv run ruff format .       # format code
uv run ruff check .        # lint
```

## Resetting a password (Admin, from the terminal)

There is no email or self-service password reset. The Admin resets a user's password:

```bash
uv run python manage.py changepassword <username>
```

## Project layout

- `config/`: project settings and root URLs
- `accounts/`: custom User (role, suspension), signup/login, reports, invite codes
- `items/`: items, tags, claims, listing, moderation, My posts / My claims
- `templates/`: base layout and shared partials
- `prd/`, `plans/`: product requirements and the phased implementation plan
- `PROMPTS.md`: log of AI prompts used during development
