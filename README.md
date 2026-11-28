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

5. Run the development server and open <http://127.0.0.1:8000/>:

   ```bash
   uv run python manage.py runserver
   ```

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
