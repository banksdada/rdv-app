# RDV Tutors — quick-stack rebuild

FastAPI + SQLModel + Postgres API (`packages/api`) and Next.js UI
(`packages/ui`), deployed on Coolify with the root `docker-compose.yml`.

Slice 1: public site, shop catalogue + browser basket, taster/enquiry
intake, token-guarded admin API. Security bar: see `SECURITY.md`.
Deploy: see `COOLIFY.md`. This build is fully standalone: own API, database, media and fonts. No
connection to any previous platform or its assets.
