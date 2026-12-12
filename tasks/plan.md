# Implementation Plan: RDV Tutors rebuild — all spec phases

Spec: `REQUIREMENTS.md` (gap analysis). Slice 1 (public site) is done and pushed
to `banksdada/rdv-app`. This plan covers everything outstanding: spec Phase 1
remainder, Phase 2, and Phase 3 decision gates.

## Architecture decisions (fixed by slice 1)

- FastAPI + SQLModel + Postgres API (`packages/api`), Next.js UI (`packages/ui`),
  Coolify compose (Postgres + API + UI, UI-only public port, `/api/*` proxied).
- One data model location (`app/models.py`), UUID ids, money in pence, UTC stored.
- Security bar from `SECURITY.md` applies to every slice: rate limits, error log,
  admin token+TOTP until accounts replace it, generic errors to visitors.
- AI (slices 6–8) uses RDV's own OpenAI key server-side, per-user rate limit +
  daily spend cap, curriculum-grounded prompts, answers labelled as AI — never
  presented as exam-board marking (spec §3.4, §9).

## Dependency order

Auth (2) → profiles/bookings (3) → dashboard (3) → question bank + practice (4)
→ progress (4) → AI assistant (5) → AI marking + flashcards (6) → planner (6)
→ payments (7) → parent/tutor dashboards (8) → reminders/uploads/migration (9).
Phase 3 items are evaluation gates, not builds, until slices 2–9 ship.

## Tasks (detail + acceptance in tasks/todo.md)

### Slice 2 — Accounts & auth (spec §8)
Register/login/reset, JWT sessions, 4 roles, parent↔student linking,
per-account failed-login lockout. Admin API gains user management.

### Slice 3 — Student profile, bookings, dashboard v1 (spec §3.1, §4.1, §6 partial)
Student profile (subjects, year group, target grade), lessons/bookings
(tutor confirms, family views), dashboard with platform links
(Classroom, Meet, Wayground, Seneca, Quizlet, Whiteboard.fi — simple links,
honestly labelled; no SSO claims).

### Slice 4 — Question bank + practice + progress v1 (spec §3.3, §3.5)
Questions by subject/level/board/topic/tier/year; MCQ + short-answer;
instant feedback; attempts recorded; My Progress trends + weak topics.

### Slice 5 — AI Study Assistant (spec §3.2)
Chat endpoint, hint-first tutoring prompt (UK curriculum, step-by-step,
no past-paper invention), per-user limits + daily spend cap, disclaimer.

### Slice 6 — AI marking, flashcards, planner (spec §3.4, §3.7, §3.6)
Photo upload → vision marking vs supplied mark scheme points → tutor-review
queue; flashcards with spaced-repetition fields; revision planner from exam
dates + available time (rules-based v1, adapts from attempts).

### Slice 7 — Payments (spec §2.7, §6)
Stripe checkout for the shop (replaces enquiry basket), order records,
parent payment history. Webhook signature verified; no card data touches our DB.

### Slice 8 — Parent portal + tutor/admin dashboard UI (spec §6, §7)
Parent: multi-child switching, schedule/attendance/results/feedback/payments.
Tutor: students, question bank CRUD, review AI marks, attendance.
Admin: users, enquiries, errors, maintenance (existing pages join up).

### Slice 9 — Comms, files, migration (spec §9 residuals)
Lesson-reminder emails via `mailer.py` + Coolify schedule; self-hosted uploads
and media (off media.base44.com); real catalogue + customer data migration
from Base44; privacy/retention notes (GDPR).

### Phase 3 gates (spec §10 Phase 3 — decide, don't auto-build)
Adaptive recommendations from attempt data · AI-generated questions/flashcards
from approved materials · interactive whiteboard eval (build vs Whiteboard.fi/API)
· standalone subscriptions (depends on slice 7 payments maturity).

## Risks and mitigations

| Risk | Impact | Mitigation |
|---|---|---|
| AI costs/abuse (chat, marking) | High | Per-user limits + daily spend hard cap (item-1 pattern), auth required |
| AI invents exam-board facts | High | Ground prompts in supplied mark schemes/materials; label AI output; tutor review queue |
| Past-paper licensing | Medium | Only RDV-owned or licensed questions in bank; no scraped papers |
| Scope creep into homework (spec §5) | Medium | Explicitly out of scope; portal = independent learning only |
| Children's data/GDPR | High | Minimal data, role-based access, retention + privacy docs in slice 9 |

## Open questions

- Google Classroom/Meet: links only for now — SSO/API feasibility per platform in slice 3 assessment.
- Stripe account + OpenAI key: RDV-owned accounts needed before slices 5–7 can run live.
- Proposal doc (spec §12 costs/timeline/ownership): write after slice-3 dashboard prototype.
