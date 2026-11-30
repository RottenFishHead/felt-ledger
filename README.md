# Felt Ledger — Django Poker Session Tracker

A responsive poker session journal built with Django class-based views, SQLite, authentication, server-persisted timers, and an SVG results dashboard.

## Run it

Requires Python 3.12+.

```bash
python -m venv .venv
source .venv/bin/activate       # Windows: .venv\\Scripts\\activate
pip install -r requirements.txt
python manage.py migrate
python manage.py runserver
```

Open http://127.0.0.1:8000/ and click **Create an account**.

## Test

```bash
python manage.py test
```

## Features

- Sign up / sign in / sign out; data segregated by account.
- Class-based `ListView`, `DetailView`, `CreateView`, `UpdateView`, `DeleteView`.
- Class-based POST-only pause, resume, finish transitions.
- Timer uses persisted seconds plus the last resume timestamp in the database. The browser only renders a live display.
- On finishing, enter cash-out and calculate P/L = cash-out − buy-in.
- Dashboard shows net profit, winning/losing session counts, win rate, and cumulative profit chart.
- SQLite for zero-config local development.

## Resell Ledger (`/resell/`)

Inventory and bookkeeping for reselling, for superusers and members of the "Resell" group. Items get a bin slot and a permanent SKU (`A16-1047`) when saved; the lowest open slot is suggested, and bins, capacities and the item counter are set in the admin under **Bin and SKU settings**. Each item moves through listed → sold → shipped (with returns and write-offs), and 24 reports cover sales, inventory, expenses, mileage, P&L and Schedule C, each downloadable as a PDF. The slot rules live in `resell/locations.py`, the report numbers in `resell/reports.py`.

## Timer design

`accumulated_seconds` stores completed running intervals. While running, elapsed time is accumulated seconds plus `now - resumed_at`. When paused or finished, that current interval is committed to stored seconds. Refreshing the page or closing the browser does not reset the clock.

**Important:** A running session continues counting even with the browser closed until it is paused or finished. Running intervals are rounded down to whole seconds at each state transition. Each user can have more than one active session.

## Money/accounting assumption

For this MVP, `buy_in` is the total amount invested (including rebuys) and `cash_out` is total chips cashed out, in dollars. Final profit is computed only for finished sessions. Break-even sessions are separate from wins and losses.

## Deployment (Fly.io)

The repo includes `Dockerfile`, `start.sh` and `fly.toml`. In production, the app uses Fly Managed Postgres through the `DATABASE_URL` secret; SQLite remains the zero-configuration local-development database. The `/data` volume stores local media when R2 is not configured. `start.sh` runs `migrate` at startup, then starts gunicorn. WhiteNoise serves static files; uploads are served only to signed-in users.

First deploy:

```bash
fly launch --copy-config --no-deploy --name <your-app-name>   # creates the app, keeps this fly.toml
fly secrets set DJANGO_SECRET_KEY="$(python -c 'import secrets; print(secrets.token_urlsafe(50))')"
fly mpg create --plan Basic --name felt-ledger-db --region lax  # Managed Postgres; see Fly pricing
fly deploy --ha=false                                           # deploy PostgreSQL-capable app code first
fly mpg attach <cluster-id> -a felt-ledger                      # sets DATABASE_URL as a Fly secret and restarts app
fly ssh console -C "python manage.py createsuperuser"
```

Later deploys: `fly deploy`. The dedicated Basic cluster keeps the database separate from other apps, encrypts connections and data at rest, and provides automatic backups retained for 10 days with point-in-time restore. See [Fly Managed Postgres pricing and backup plans](https://docs.fly.io/postgres/). `fly mpg attach` stores the connection URL as a Fly secret; don't paste it into source files or logs.

When switching an existing app, attaching PostgreSQL starts with an empty database. The former `/data/db.sqlite3` is left on the volume and is not imported or deleted.

### Photos in Cloudflare R2

`fly.toml` names the R2 endpoint and bucket. Once the keys are set, new photos are stored in R2 under `resell-images/<upload date>/<SKU>_<name>.jpg` and receipts under `resell-images/receipts/<upload date>/` (still served only to signed-in resell users, through `/media/`). Fly Managed Postgres handles production database backups. The `backup_db` management command and R2 database backups are only for SQLite deployments.

```bash
fly secrets set R2_ACCESS_KEY_ID=… R2_SECRET_ACCESS_KEY=…     # an R2 API token with read & write on the bucket
fly ssh console -C "python manage.py copy_media_to_r2"         # once: copy existing photos/receipts to R2
```

For PostgreSQL backup restores, use `fly mpg restore` or the Fly dashboard's Managed Postgres restore controls.
