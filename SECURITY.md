# Security — RDV rebuild (slice 1) vs global_test.md

Status of each global_test.md item for the quick-stack rebuild. **Not yet approved
for production sign-off** — items marked Partial have a named remainder.

| # | Item | Status |
|---|---|---|
| 1 | Rate limits (per user/IP), daily spend cap, signup domain check, 10-min email dedupe | **Done for slice 1 surface** — see below |
| 2 | Debug off in prod, no traces to visitors, custom 404/500 | **Done** |
| 3 | Admin path from env, admin 2FA, failed-login lockout | **Done for token API** (TOTP optional-but-supported; accounts+TOTP in slice 2) |
| 4 | Attacker survey | **Done** — this file, §Survey. Fixes await your choice per item. |
| 5 | Error logging + admin page; uptime check | **Done (DB log + admin page)**; uptime = instructions §Uptime |
| 6 | Outside services inventory + failure behaviour | **Done** — §External services |
| 7 | SPF/DKIM/DMARC, mail test command, bounce suppression | **Records documented** §Email; test command + suppression **done**; DNS applies at your registrar |
| 8 | Maintenance modes (closed / read-only), admins always in | **Done** |
| 9 | Scheduled off-server backup + restore walkthrough | **Script done, local restore validated**; Coolify schedule + remote target need your accounts (§Backup) |

## What was added (item 1 detail)

Only one public write endpoint exists in slice 1: `POST /api/taster-requests`
(no email is sent and no paid API is called yet — reminders/AI arrive in slices 4–5
behind the same limiter).

- **Per-IP rate limit:** 5 public POSTs/minute/IP → `429` with a plain message.
  Per-user limits arrive with slice-2 accounts (same limiter, keyed by user id).
- **Daily hard cap:** `MAX_DAILY_PUBLIC_POSTS` (default 1000/day, UTC) → `429` beyond it.
- **Dead-domain rejection:** enquiry emails are DNS-checked (MX/A) via `email-validator`
  when `EMAIL_DELIVERABILITY_CHECK=true`; nonexistent domains get `422`.
- **10-minute dedupe:** a second enquiry from the same email inside
  `ENQUIRY_DEDUPE_MINUTES` (default 10) gets `429` before anything is stored/sent.
- Limiter is in-memory (single Coolify container). Multi-instance → move to Redis.

## Item 2 detail

`APP_ENV=production` (set in compose) removes `/docs`, `/redoc`, `/openapi.json`.
Unhandled exceptions return `{"error":"Internal server error"}` — no trace, no settings.
UI has bespoke `not-found`, `error` and `global-error` pages in RDV's design.

## Item 3 detail

Admin API lives under `ADMIN_PATH` (env, default `/admin`). Auth = Bearer token
(constant-time compare) + optional TOTP (`ADMIN_TOTP_SECRET`, header `X-Admin-TOTP`,
pyotp). 5 failed attempts / `ADMIN_FAIL_WINDOW_MINUTES` (15) from one IP → `429` lockout.
Limiters key on `X-Forwarded-For` when `TRUST_PROXY_HEADERS=true` (Coolify/Traefik).

## Item 5 detail — errors + uptime

Every unhandled server error is saved to `error_logs` (method, path, status, user
label, detail, trace) and readable at the admin errors page (`/admin/errors` in the
UI, or `GET {ADMIN_PATH}/errors`). Sentry can replace/add later: add SDK + DSN env,
keep the DB log as fallback.

### Uptime check (do this in Coolify/your monitor account)

1. Coolify → resource → **Notifications** (webhook/email) for deploy + health failures.
2. Free external check: UptimeRobot → new monitor → HTTP(s) → `https://<domain>/health`
   every 5 min → alert email. Also monitor `/` (200) — `/health` alone misses UI faults.
3. Compose already healthchecks `db` (pg_isready) and `api` (`/health`); `ui` depends on
   a healthy `api`.

## Item 6 — outside services

| Service | Used for | When it's down / out of credit, visitors see | Alert |
|---|---|---|---|
| PostgreSQL (compose `db`) | all data | API 500s → UI error page; home page still renders (static shell) | Compose healthcheck fails → Coolify notification; errors land in `error_logs` |
| `media.base44.com` / `base44.app` media | hero video + images (until slice 5 self-hosts) | broken/blank images, layout intact | none automatic — migrate assets in slice 5 |
| Google Fonts | Hedvig/Inter typefaces | fallback serif/sans, no breakage | none needed |
| DNS (deliverability check) | MX/A lookup on enquiry emails | if DNS is down, check fails closed → valid enquiries may 422; set `EMAIL_DELIVERABILITY_CHECK=false` as emergency valve | enquiry errors visible in admin list gaps; watch `error_logs` |
| SMTP (not yet sending) | future reminders | `MailNotConfigured` raised, never silently dropped | mailtest CLI + slice-5 alerting |

## Item 7 — email for rdvtutors.co.uk

Slice 1 sends no mail. When reminders launch (slice 5), set these records first.
Assumes Google Workspace mail (adjust the SPF include if another host sends):

```
SPF:    rdvtutors.co.uk  TXT  "v=spf1 include:_spf.google.com -all"
DKIM:   google._domainkey.rdvtutors.co.uk  CNAME  google._domainkey.googlehosted.com
        (enable first in Google Admin -> Apps -> Google Workspace -> Gmail -> Authenticate email)
DMARC:  _dmarc.rdvtutors.co.uk  TXT  "v=DMARC1; p=none; rua=mailto:admin@rdvtutors.co.uk; fo=1"
```

Move DMARC `p=none` → `p=quarantine` → `p=reject` over ~2 weeks of clean reports.
Verify: `dig +short TXT rdvtutors.co.uk`, `dig +short TXT _dmarc.rdvtutors.co.uk`,
`dig +short CNAME google._domainkey.rdvtutors.co.uk`.

- Test command: `python -m app.mailtest you@example.com` (needs `SMTP_HOST/PORT/USER/PASSWORD/FROM` env).
- Bounces: `mailer.suppress()` writes to `suppressed_emails`; `send_email` refuses
  suppressed addresses. Wire bounce webhooks (provider) into `suppress()` in slice 5.

## Item 8 — maintenance modes

Admin API: `PATCH {ADMIN_PATH}/settings/maintenance {"mode":"closed"|"readonly"|"off"}`.
Closed → friendly page on the UI + `503` on the API (health + admin always pass).
Read-only → site/shop browse normally, enquiry POSTs get `503` with a friendly message.
Status is public at `GET /api/maintenance`.

## Item 9 — backup

`scripts/backup.sh` dumps Postgres (`pg_dump`) to `backups/rdv-<stamp>.sql.gz`, copies
off-server via rclone when `BACKUP_REMOTE` is set, prunes after `BACKUP_RETENTION_DAYS` (14).
Validated locally on SQLite: dump → restore into a fresh DB → 5 products + 1 enquiry present.

Coolify schedule (on the **db** service — its `pg_dump` matches Postgres 16):
Scheduled Tasks → cron `0 2 * * *` → command `/scripts/backup.sh` won't exist in that
image; instead mount the repo script or run: schedule on **api** after adding
`postgresql-client` — simplest reliable path: Coolify scheduled task on the `db`
container running `sh -c "pg_dump $DATABASE_URL | gzip > /backups/rdv-$(date +%Y%m%d-%H%M%S).sql.gz"`
plus your `BACKUP_REMOTE` copy step. Restore: `gunzip -c rdv-*.sql.gz | psql <test-db-url>`,
then `SELECT count(*) FROM products;` to confirm.

## Survey (item 4) — attacker view of the slice-1 surface

Surface: public pages, shop catalogue (read), enquiry form (write), token admin API,
basket in browser localStorage, media hotlinked from Base44. **No fixes applied from
this survey — your call per row.**

### High
- **Admin token is a single shared secret.** Leaked = full catalogue/enquiries control.
  *Recommendation:* slice-2 accounts with per-admin passwords + mandatory TOTP; rotate
  token now-ish, treat `ADMIN_TOTP_SECRET` as required in production.
- **Enquiry PII at rest, no encryption/access audit.** Names/emails/phones of parents
  sit in Postgres readable by anyone with the admin token. *Recommendation:* slice-2
  role-based access + audit log on enquiry reads; document retention (delete enquiries
  after booking/contact window).

### Medium
- **In-memory rate limits reset on restart and don't shard.** Attacker can flood after
  each deploy/restart until buckets refill. *Recommendation:* Redis limiter before
  marketing push; keep daily hard cap meanwhile.
- **Deliverability check fails closed on DNS outage** — availability vs spam trade-off
  already noted; also MX lookups themselves can be slow. *Recommendation:* cache +
  short DNS timeout in slice 2.
- **Hotlinked Base44 media** — third party can alter/remove assets under the site.
  *Recommendation:* self-host in slice 5 (already planned).
- **No CAPTCHA on enquiry form.** Rate limit + dedupe blunt bots, not targeted spam.
  *Recommendation:* Turnstile/hCaptcha on the form in slice 2.

### Low
- **UUIDs are `uuid4` hex (32 chars)** — fine, keep.
- **`X-Forwarded-For` trusted when `TRUST_PROXY_HEADERS=true`** — correct behind
  Coolify/Traefik; dangerous if the API port is ever exposed directly. Keep api internal.
- **Error log stores traces** — traces can contain request-derived strings; admin-only
  read, but prune old rows in slice 2.

## Test evidence

`packages/api/tests/test_security.py` (11 tests) covers items 1, 2, 3, 5, 7, 8;
`tests/test_api.py` covers the slice-1 behaviour. Run: `cd packages/api && python -m pytest tests/ -q`.
