# Proposal — RDV Tutors Website Redevelopment & AI-Powered Learning Platform

**Prepared for:** RDV Tutors (rdvtutors.co.uk)
**Basis:** Final Requirements Specification (website redevelopment + Smart Learning Hub)
**Status note:** A working prototype covering most of Phase 1 and much of Phase 2 already
exists (built and tested during discovery). Costs below are shown as full-engagement
values, with the remaining-to-launch cost if you proceed from that prototype.

All figures GBP, exclusive of VAT. Third-party fees (hosting, AI usage, Stripe) are
pass-through at cost — accounts are opened in RDV Tutors' name.

---

## 1. What we recommend (spec §12A)

One connected platform, not a website plus bolt-ons:

- **Public website + student/parent/tutor portal in a single application** — families
  enquire, register and learn in one place with one login per person.
- **Stack:** Next.js front end; FastAPI (Python) API; PostgreSQL database; deployed on
  Coolify (your own server, no per-seat platform fees). This is a mainstream, scalable
  stack with a large hiring/maintenance pool.
- **AI-ready by design:** the assistant and marking run through one server-side AI
  gateway, so models/providers can be swapped by configuration as prices/features move.
- **Security built in from day one** (per your global test standard): rate limits and
  spending caps on every form/AI call, admin two-factor, error logging, scheduled
  backups, maintenance modes.

## 2. AI functionality (spec §12B)

- **AI Study Assistant:** chat that explains step-by-step, gives hints before answers,
  follows up, and is grounded to UK curricula. Guardrails: it must not invent exam-board
  specifications, mark schemes or past-paper content — it says so and defers to the tutor.
- **AI answer marking:** photo of handwritten work → transcription, mark-by-mark feedback
  (marks gained/lost, model points, next steps). Always labelled AI-generated, never
  presented as official board marking; tutors review in a queue and can override.
- **AI flashcards:** generated only from approved material you supply; checked by the student/tutor.
- **Cost control:** per-student rate limits and a hard daily cap, so usage bills stay predictable.

## 3. Existing platform integrations (spec §12C) — honest assessment

| Platform | Feasible now | Realistic ceiling |
|---|---|---|
| Google Meet | Lesson links in the portal | Links (no WH institutional SSO without Workspace admin project) |
| Google Classroom | Link from dashboard | Links + manual enrolment; full API sync is a separate project |
| Wayground (Quizizz) | Link from dashboard | Links; no public student SSO/API for results |
| Seneca Learning | Link from dashboard | Links; no public API/SSO |
| Quizlet | Link from dashboard (until RDV flashcards replace it) | Links |
| Whiteboard.fi | Link from dashboard | Links; in-house whiteboard evaluated in Phase 3 |

A central RDV dashboard does **not** sign students into those services automatically —
each keeps its own login today. Phase 1 delivers the single front door with links;
deeper SSO/API work is only pursued where a platform genuinely offers it.

## 4. Phased delivery and costs (spec §10, §12D)

### Planning & discovery — £1,500–£2,500 (1–2 weeks)
Requirements workshops, clickable design direction, integration feasibility sign-off,
prototype agreement (spec §13). *Prototype already built — this step can be credited against it.*

### Phase 1 — Website + core portal — £14,000–£22,000 (6–10 weeks)
Public website redesign (home, about, tuition models, subjects/levels, testimonials),
enquiry/registration, bookshop with basket, four account types with password reset and
parent↔child linking, student dashboard with platform links and Meet access, initial
practice question bank, AI Study Assistant, basic progress tracking, admin dashboard.
**Remaining to launch from the existing prototype: £4,000–£7,000** (deployment, content
load, hardening, training).

### Phase 2 — Intelligent learning & assessment — £8,000–£14,000 (4–7 weeks)
AI answer marking with tutor review, revision planner, flashcards with spaced
repetition, enhanced progress analytics, parent progress reports, expanded question bank.
*(Core of this phase already prototyped; remaining cost toward the lower end.)*

### Phase 3 — Expanded EdTech platform — from £3,000 discovery, then scoped
Adaptive recommendations, AI-generated questions/flashcards from approved materials,
interactive whiteboard build-vs-buy evaluation, standalone subscription products.
Priced after a fixed discovery sprint so you only build what the data justifies.

### Acceptance & handover — included
Deployment to your Coolify server, staff training session, documentation
(deploy, admin, backup/restore, support), and a 4-week post-launch bug-fix window.

## 5. Running costs (spec §12D)

| Item | Estimate | Notes |
|---|---|---|
| Coolify server (VPS, 4GB+) | £20–£60 /month | Your server, your data; scales by resizing |
| Domain (.co.uk) | ~£10 /year | Renewable |
| AI usage (assistant + marking) | £10–£60 /month at launch volumes | Hard daily cap; usage dashboard; model prices change — budget reviewed monthly |
| Stripe | 1.5% + 20p per UK card | Only if card payments enabled; bank transfer is free |
| Email (SMTP / existing Google Workspace) | £0–£10 /month | Reminder/reset email |
| Backups storage (off-server) | £0–£5 /month | |

## 6. Maintenance & support (spec §12D)

| Tier | Monthly | Includes |
|---|---|---|
| **Essential** | £150 | Hosting monitoring, security updates, monthly backup-restore check, email support |
| **Standard** | £300 | Everything in Essential + uptime alerts handled for you, quarterly improvements, 2 hrs small changes/month |
| **Premium** | £500 | Everything in Standard + priority support, monthly progress/content review, 5 hrs changes/month |

## 7. Ownership (spec §12E)

- RDV Tutors owns the **code, database, content and accounts** (server, AI and Stripe
  accounts opened in RDV's name from day one).
- Source code held in RDV's own GitHub organisation with full history; handover includes
  admin credentials, deployment docs and backup/restore runbook.
- Backups: automated daily database backups stored off-server; restore tested before sign-off.
- You can change supplier at any time — standard mainstream open-source stack, no proprietary lock-in.

## 8. Assumptions & exclusions

- Tutor/staff time for content (questions, mark schemes, photos) supplied by RDV; past papers
  only used with correct licensing.
- Google Workspace / platform admin actions (e.g. Classroom enrolment) done by RDV or with RDV admin access.
- Content writing/copy beyond what's supplied is chargeable at the day rate.
- Estimates assume one decision-maker and weekly feedback cycles; delays extend timeline, not scope.

## 9. Next steps

1. Agree Phase 1 scope against the working prototype (this is the §13 checkpoint).
2. Sign off this proposal and open the RDV-owned accounts (server, AI, Stripe if wanted).
3. Fixed-price confirmation for Phase 1 remaining works, then deploy → train → handover.
