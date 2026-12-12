# Task list — RDV rebuild (see tasks/plan.md)

## Slice 1 — Public site (done)
- [x] Public website, enquiry intake, shop catalogue + basket, admin token API, Coolify compose, global_test security bar, demo-data purge

## Slice 2 — Accounts & auth
- [x] User model + password hashing + JWT; register (student/parent), login, /me, forgot/reset
- [x] Failed-login lockout per account+IP; public register cannot self-assign tutor/admin
- [x] Parent↔student linking (link by email, list my students)
- [x] Admin user management (create tutor/admin, list users)
- [x] UI: real /login, /register, /forgot-password, /reset-password pages
- **Acceptance:** register→login→/me works end-to-end; wrong password 401; 5 fails lock; reset flow works; tests green; UI builds
- **Verification:** `pytest tests/` + `next build` + curl register/login/me

### Checkpoint: after slice 2
- [x] All tests pass, UI builds, auth flow proven by curl

## Slice 3 — Profile, bookings, dashboard v1
- [x] Student profile fields (subjects, year group, target grade)
- [x] Bookings/lessons CRUD (tutor confirms; family reads own)
- [x] Dashboard: welcome, subjects, upcoming lessons + Meet links, platform links (6 platforms, labelled as external sign-in)
- **Acceptance:** tutor confirms a lesson → student/parent dashboard shows it with Meet link

## Slice 4 — Question bank, practice, progress
- [x] Question model + admin CRUD (subject/level/board/topic/tier/year/type/answer/explanation)
- [x] Practice UI: MCQ + short answer, instant feedback, attempts recorded
- [x] My Progress: scores by subject/topic, trends, weak topics
- **Acceptance:** student completes a quiz → attempt saved → progress shows trend + weak topic

## Slice 5 — AI Study Assistant
- [x] Chat endpoint (RDV OpenAI key, hint-first curriculum prompt, follow-ups)
- [x] Per-user rate limit + daily spend cap; "AI-generated" labelling
- **Acceptance:** signed-in student gets step-by-step help; limits trip at caps; anon gets 401

## Slice 6 — AI marking, flashcards, planner
- [x] Answer photo upload + vision marking vs mark-scheme points; tutor review queue; disclaimer
- [x] Flashcards (topic sets, spaced-repetition due dates, progress)
- [x] Revision planner (exam dates + available time → timetable, tracks completion)
- **Acceptance:** photo marked with per-point feedback; flashcards reschedule on review; planner produces dated plan

## Slice 7 — Payments
- [x] Bank-transfer checkout (order → bank details + reference → admin confirms) — done ahead of Stripe
- [x] Stripe checkout for shop orders; webhook verification; order records; parent payment history
- **Acceptance:** test-mode purchase completes; order + payment visible to parent; bad webhook rejected

## Slice 8 — Parent portal + tutor/admin dashboard UI
- [x] Parent: multi-child view (schedule, attendance, results, feedback, payments, announcements)
- [x] Tutor: students, question bank, AI-review queue, attendance
- [x] Admin UI joins existing pages (users, enquiries, errors, maintenance)
- **Acceptance:** each role sees only its data; parent switches children in one account

## Slice 9 — Comms, files, migration
- [x] Reminder emails (mailer + Coolify schedule), bounce suppression wired
- [x] Self-hosted uploads/media (media moved into packages/ui/public/media); real catalogue + customer migration from Base44
- [x] GDPR/privacy + retention docs published in-app (/privacy)
- **Acceptance:** reminder sends in test; site has zero base44.com asset refs; migrated data verified by counts

## Phase 3 gates (decide after slice 9)
- [ ] Adaptive recommendations review
- [ ] AI-generated questions/flashcards policy (approved materials only)
- [ ] Whiteboard build-vs-buy evaluation
- [ ] Standalone subscriptions feasibility
