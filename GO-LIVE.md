# Go live — simple steps

Everything below happens in Coolify and your registrar. No code changes needed.

## 1. Create the app in Coolify (10 minutes)

1. Coolify → **New Resource → Docker Compose**.
2. Repository: `github.com/banksdada/rdv-app`, branch **`main`**.
3. Leave the compose file as `docker-compose.yml`.
4. **Domains:** give `rdvtutors.co.uk` to the **ui** service only (port `3000`).
   Leave `api` and `db` private — the website proxies to them internally.

## 2. Paste these environment variables

Coolify → your resource → **Environment**. Invent long random values where marked:

| Variable | Value |
|---|---|
| `POSTGRES_PASSWORD` | long random phrase |
| `ADMIN_API_TOKEN` | long random phrase |
| `ADMIN_PATH` | a secret word, e.g. `/manage-4839` |
| `AUTH_SECRET` | long random phrase (needed for logins) |
| `AI_API_KEY` | your AI key (assistant + marking) |
| `CRON_SECRET` | long random phrase (lesson reminders) |
| `ADMIN_TOTP_SECRET` | optional — leave blank to start |
| `BANK_SORT_CODE` / `BANK_ACCOUNT_NAME` / `BANK_ACCOUNT_NUMBER` | optional — shown to customers after ordering |
| `STRIPE_SECRET_KEY` / `STRIPE_WEBHOOK_SECRET` | optional — leave blank; bank transfer works without |
| `CORS_ORIGINS` | `https://rdvtutors.co.uk` |
| `SEED_ON_STARTUP` | `false` (leave as is — no demo products) |
| `PUBLIC_URL` | `https://rdvtutors.co.uk` (used in reset-email links) |
| `ADMIN_NOTIFY_EMAIL` | inbox that gets an email for every new website enquiry |
| `SMTP_HOST` / `SMTP_PORT` / `SMTP_USER` / `SMTP_PASSWORD` / `SMTP_FROM` | your mail provider's settings — needed for password-reset and reminder emails. Test in the api terminal: `python -m app.mailtest you@your-email.com` |

SMTP email variables (`SMTP_HOST`, `SMTP_PORT`, `SMTP_USER`, `SMTP_PASSWORD`, `SMTP_FROM`)
are only needed for reminder/reset emails — add them when ready (see `SECURITY.md`).

## 3. Deploy and check

1. **Deploy.** Wait until `db`, `api`, `ui` are healthy (about 2–4 minutes first time).
2. Open `https://rdvtutors.co.uk` — home page should load.
3. Open `/shop` — should be empty ("New resources are coming soon"). That's correct.
4. Open `/register` — create a test parent account, then check `/portal` opens.

## 4. Add your real products

Export your product list from the old platform, convert prices to pence
(£14.99 → `1499`), then run one call (replace domain/values):

```bash
curl -X POST -H "Authorization: Bearer YOUR_ADMIN_API_TOKEN" -H "Content-Type: application/json" \
  https://rdvtutors.co.uk/ADMIN_PATH/products/import \
  -d '{"products":[{"name":"GCSE Maths Guide","category":"Revision guide","subject":"Maths","price_pence":1499}]}'
```

Duplicates are skipped safely. Check `/shop` afterwards.

## 5. Create tutor accounts

```bash
curl -X POST -H "Authorization: Bearer YOUR_ADMIN_API_TOKEN" -H "Content-Type: application/json" \
  https://rdvtutors.co.uk/ADMIN_PATH/users \
  -d '{"name":"Tutor Name","email":"tutor@rdvtutors.co.uk","password":"a-strong-password","role":"tutor"}'
```

## 6. Turn on the extras (each optional, do in this order)

1. **Lesson reminders:** Coolify → Scheduled Tasks → every 15 minutes:
   `curl -X POST -H "X-Cron-Secret: YOUR_CRON_SECRET" https://rdvtutors.co.uk/api/internal/reminders/run`
   (needs the SMTP variables above to actually send email).
2. **Backups:** Coolify → **db** service → Scheduled Tasks, daily:
   `pg_dump "$DATABASE_URL" | gzip > /backups/rdv-$(date +%Y%m%d-%H%M%S).sql.gz`
3. **Email records (SPF/DKIM/DMARC):** copy the exact records from `SECURITY.md` into your DNS.
4. **Uptime check:** free monitor on `https://rdvtutors.co.uk/health` (steps in `SECURITY.md`).

## 7. Point the domain at Coolify

In your registrar/DNS, point `rdvtutors.co.uk` (and `www`) to this Coolify server
(A/AAAA records per Coolify's domain screen). Coolify issues HTTPS automatically.
Wait for DNS (usually minutes), then re-open the site and run step 3 checks again.

## First production accounts (the demo logins do NOT exist in production)

Production starts with zero accounts — by design. Create yours like this:

1. **Students/parents:** they self-register at `/register` on the live site (use a real
   email — production rejects undeliverable domains).
2. **First admin:** in Coolify, open a terminal on the **api** service and run:

```bash
BOOTSTRAP_ADMIN_EMAIL=you@rdvtutors.co.uk BOOTSTRAP_ADMIN_PASSWORD='choose-a-strong-password' python -m app.bootstrap_admin
```

3. **Tutors / extra admins:** one API call with your admin token:

```bash
curl -X POST -H "Authorization: Bearer YOUR_ADMIN_API_TOKEN" -H "Content-Type: application/json" \
  https://rdvtutors.co.uk/ADMIN_PATH/users \
  -d '{"name":"Tutor Name","email":"tutor@rdvtutors.co.uk","password":"a-strong-password","role":"tutor"}'
```

## Demo accounts (local preview only — never in production)

Fill the portal with sample users and content:

```bash
cd packages/api && python -m app.seed_demo
```

| Role | Email | Password |
|---|---|---|
| Student | demo-student@example.com | demo-pass-123 |
| Parent | demo-parent@example.com | demo-pass-123 |
| Tutor | demo-tutor@example.com | demo-pass-123 |
| Admin | demo-admin@example.com | demo-pass-123 |

Includes a linked parent↔student, practice questions with attempts/progress,
bookings (requested/confirmed/completed), flashcards, a planner, sample markings,
enquiries and orders. Safe to re-run (no duplicates). Do not run this on production.

## If something goes wrong

- **502 / site down:** check the ui service logs in Coolify; the error log page is at
  `https://rdvtutors.co.uk/ADMIN_PATH/errors` (with your admin token).
- **Need a pause:** admin call to set maintenance mode — see `COOLIFY.md`.
- **First Docker build fails:** that's the one step never tested from the dev machine —
  read the build log; it usually names the exact line. Database volume `pgdata` keeps
  your data across redeploys.

## Whiteboard (Excalidraw) for live problem-solving

Tutors start a shared board from **Tutor dashboard → Confirmed lessons → Start whiteboard**;
families see **Join whiteboard** on the lesson. Boards are end-to-end encrypted and not stored.

1. Deploy Excalidraw (`excalidraw/excalidraw`) on its own domain, e.g. `https://board.example.com`.
2. For live drawing together, also deploy `excalidraw/excalidraw-room` (port `3002`) on its own domain,
   e.g. `https://room.example.com`, with `CORS_ORIGIN` set to the board's address.
3. The standard board image points at Excalidraw's public sync server. To use your own room server,
   give the board service `ROOM_URL=https://room.example.com` and the start command in `docker-compose.yml`
   (the `whiteboard` service), which swaps the address at start-up.
4. On the **api** service set `WHITEBOARD_URL=https://board.example.com` (no trailing slash) and redeploy.
   Leave it blank to switch whiteboards off.
