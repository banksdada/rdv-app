# Deploying the RDV rebuild on Coolify (quick-stack)

Branch: `main` (repo: `banksdada/rdv-app`) — FastAPI + SQLModel + Postgres API, Next.js UI.
The Base44 app on `main` stays live until the rebuild reaches parity.

## Create the resource

1. Coolify → **Resources → New → Docker Compose** (or "Git" with compose build pack).
2. Repository: `github.com/banksdada/rdv-app`, branch `main`.
3. Compose file: `docker-compose.yml` (repo root). Services: `db`, `api`, `ui`.
4. **Domains:** assign your domain to the **ui** service only (target port `3000`).
   `api` and `db` have no published ports — the UI proxies `/api/*` to `api:8000`
   over the internal Compose network.
5. **Environment variables** (Coolify env tab — never commit values):

   | Key | Value |
   |---|---|
   | `POSTGRES_PASSWORD` | long random |
   | `ADMIN_API_TOKEN` | long random (guards `/admin/*` until slice-2 auth) |
   | `CORS_ORIGINS` | `https://<your-domain>` |

6. Deploy. `api` seeds 5 placeholder products on first start (`SEED_ON_STARTUP=true`);
   real catalogue rows are added via `/admin/products` (Bearer `ADMIN_API_TOKEN`).

## Verify after deploy

```bash
curl https://<domain>/            # 200, RDV home page
curl https://<domain>/shop        # 200, seeded products render
curl https://<domain>/api/products
curl -H "Authorization: Bearer $ADMIN_API_TOKEN" https://<domain>/admin/products
```

Note: `/admin/*` is not rewritten by Next — call the API's public Coolify URL if you
expose one, or run admin calls from inside the `api` container / a Coolify terminal.
Direct `curl https://<domain>/api/products` works through the Next rewrite.

## Before go-live — demo data (simple checklist)

1. Set `SEED_ON_STARTUP=false` (already the default). Demo products are never created in production.
2. If demo products ever appear (you seeded for a look), remove them in one call:
   `curl -X POST -H "Authorization: Bearer $ADMIN_API_TOKEN" https://<domain><ADMIN_PATH>/settings/purge-demo-data`
   It deletes only rows flagged `is_seed` — real products are untouched.
3. Add your real products with `POST <ADMIN_PATH>/products` (same header).
4. Set strong `POSTGRES_PASSWORD`, `ADMIN_API_TOKEN`, a secret `ADMIN_PATH`, and `ADMIN_TOTP_SECRET`.

## Security & operations (global_test.md)

Full status: `SECURITY.md`. Coolify-specific notes:

- **Env:** set `APP_ENV=production` (compose does), `ADMIN_PATH` (obscure prefix),
  `ADMIN_TOTP_SECRET` (generate: `python3 -c "import pyotp; print(pyotp.random_base32())"` —
  needs pyotp from `requirements.txt`), `EMAIL_DELIVERABILITY_CHECK=true`.
- **Error log page:** `<domain>/admin/error-log` (UI page; API at your `ADMIN_PATH` + `/errors`).
  The UI proxies admin calls same-origin; `api` stays unexposed.
- **Maintenance mode (admin token required):**
  `curl -X PATCH -H "Authorization: Bearer $ADMIN_API_TOKEN" -d '{"mode":"closed"}' https://<domain><ADMIN_PATH>/settings/maintenance`
  Modes: `closed` (friendly page + API 503), `readonly` (writes blocked), `off`.
- **Backup (item 9):** on the **db** service add a Scheduled Task, cron `0 2 * * *`,
  command: `pg_dump "$DATABASE_URL" | gzip > /backups/rdv-$(date +%Y%m%d-%H%M%S).sql.gz`
  — or mount `scripts/backup.sh` + rclone for off-server copies (`BACKUP_REMOTE`).
  Restore check: `gunzip -c /backups/rdv-<stamp>.sql.gz | psql "$TEST_DATABASE_URL"` then query counts.
- **Uptime:** Coolify Notifications + external monitor on `https://<domain>/health` and `/`
  (see SECURITY.md §Uptime).

## Reminders, card payments, dashboards

- **Lesson reminders (every 15 min):** set `CRON_SECRET` + SMTP env, then a Coolify
  Scheduled Task (or cron elsewhere):
  `curl -X POST -H "X-Cron-Secret: $CRON_SECRET" https://<domain>/api/internal/reminders/run`
  Emails confirmed lessons starting within 2 hours, once per booking (bounce-suppressed addresses skipped).
- **Card payments (optional):** set `STRIPE_SECRET_KEY` + `STRIPE_WEBHOOK_SECRET`; add webhook
  endpoint `https://<domain>/api/stripe/webhook` for `checkout.session.completed`.
  Without keys the shop simply uses bank transfer (friendly 503 on the card button).
- **Dashboards:** parents `/portal/child`, tutors `/portal/tutor`, errors `/admin/error-log`.

## Moving your existing catalogue in (slice 9)

All media and fonts are self-hosted (`packages/ui/public/media/`, `packages/ui/public/fonts/`) — the site makes no asset requests to any previous platform.

Catalogue: export the Product list from your previous platform (data view / CSV export),
convert `price` (pounds) to `price_pence`, then import in one call:

```bash
curl -X POST -H "Authorization: Bearer $ADMIN_API_TOKEN" -H "Content-Type: application/json" \
  https://<domain><ADMIN_PATH>/products/import \
  -d '{"products":[{"name":"GCSE Maths Guide","category":"Revision guide","subject":"Maths","level":"GCSE","price_pence":1499,"description":"..."}]}'
```

Duplicates by name are skipped, so re-running is safe. Accounts/bookings history
migrates manually per family if needed — new accounts are created fresh on this platform.

## Updates

Push to `main` → redeploy the resource. Postgres data lives in the
`pgdata` volume; redeploys don't wipe it.

## Local development (no Docker needed)

```bash
# API (SQLite file, seeded)
cd packages/api && python3 -m venv .venv   # Python 3.12 to match the image
.venv/bin/pip install -r requirements-dev.txt
SEED_ON_STARTUP=true .venv/bin/uvicorn app.main:app --port 8000

# UI (proxies /api to localhost:8000)
cd packages/ui && npm ci && npm run dev    # http://localhost:3000
```

Full environment with Postgres: copy `.env.example` to `.env`, then
`docker compose up --build` (requires Docker).

## Slices still to come

1. **Slice 1 (this branch):** public site, shop catalogue + basket, taster/enquiry intake, admin token API. ✅
2. **Slice 2:** real auth (parent/student/tutor roles, password reset), `/portal/*` pages, bookings scheduling.
3. **Slice 3:** payments (Stripe checkout replacing the enquiry basket note), invoices/statements PDFs.
4. **Slice 4:** study tools — flashcards, planner, AI marking + study assistant (own OpenAI key), progress reports.
5. **Slice 5:** lesson-reminder emails (own mailer + Coolify schedule hitting an internal endpoint), file uploads self-hosted, media assets moved off `media.base44.com`, real product catalogue + customer data migration from Base44.
