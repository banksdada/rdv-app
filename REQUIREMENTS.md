# Requirements check — RDV Tutors Website Redevelopment spec vs the rebuild

Verdict up front: **slice 1 (public website) is built and tested. The full spec is
not met yet** — the Smart Learning Hub portal, accounts, payments and AI are
planned slices 2–5. This file is the honest section-by-section position.

| Spec | Status | Evidence / gap |
|---|---|---|
| §2.1 Homepage (intro, tuition options, achievements/testimonials, Smart Learning Hub intro, CTAs, responsive) | **Met** (logins partial) | Hero/Intro/About/Services/Testimonials/PortalShowcase/Taster/SmarterLearning ported. Enquire + Book-a-taster work; Student/Parent login is real since slice 2 (accounts, portal v1) |
| §2.2 About RDV | **Met** | AboutSection (background, philosophy, tutor expertise) |
| §2.3 One-to-one + group tuition explained, enquire path | **Met** | TuitionModels + ServicesSection; enquiry form captures model + availability |
| §2.3 No Bronze/Silver/Gold packages | **Met** | Verified by search: no such packages anywhere in the rebuild |
| §2.4 Subjects + levels (KS2–A-Level, 11+, BTEC) | **Partial** | Covered in homepage sections; no dedicated per-subject pages yet |
| §2.5 Enquiry/registration (details, year group, subjects, model, availability, needs) | **Met form; partial follow-up** | All fields + validation + admin listing work. On-screen confirmation yes; email confirmation/follow-up **not yet sent** (mailer exists, unused until slice 5) |
| §2.6 Testimonials + achievements | **Met** | Testimonials section ported |
| §2.7 Bookshop (listings, basket, secure checkout, payments, orders) | **Partial** | Listings/pricing/basket ✅. Bank-transfer checkout live (order → bank details + reference → admin confirms payment). Card/Stripe = slice 7 remainder |
| §3 Smart Learning Hub portal (dashboard, AI assistant, question bank, AI marking, My Progress, planner, flashcards) | **Partial — v1 in slice 2** | Portal live: identity, linked children, profile, lesson requests + Meet links, platform links, AI Study Assistant (slice 5, live-verified). Practice + progress (slice 4), AI assistant (5), AI marking + flashcards + planner (6, vision live-verified) all live |
| §4 Existing platforms (Classroom/Meet/Wayground/Seneca/Quizlet/Whiteboard.fi) | **Partial** | Named in the showcase copy only. Central dashboard links, SSO/API/embed assessment = slice 2 |
| §5 Homework: do NOT build a homework system | **Met** | Correctly absent — portal scope stays independent learning/AI/revision |
| §6 Parent portal (schedules, attendance, results, payments, multi-child) | **Not yet** | Slice 2–3 |
| §7 Tutor/admin dashboard (accounts, enquiries, resources, question banks, AI review, attendance) | **Partial** | Token-guarded admin API: products, enquiries, questions, users, errors, maintenance. Dashboard UI = slice 8 |
| §8 Four account types, reset, roles, linking | **Partial — done in slice 2** | Register (student/parent), login+lockout, JWT sessions, password reset, parent↔student linking, admin-created tutor/admin accounts. Tutor/admin self-serve UI arrives slice 8 |
| §9 Tech/security (scalable stack, AI APIs, secure DB, payments, uploads, mobile/SEO, analytics, GDPR, backups) | **Partial** | Stack/DB/backups/security bar ✅ (SECURITY.md). Payments, uploads, analytics, GDPR docs land with their features |
| §10 Roadmap | **Phase 1 partial** | Done: public site + enquiry. Outstanding Phase 1: auth, dashboard, platform access, resource library, AI assistant, quizzes, progress, admin dashboard. Phases 2–3 not started |
| §11 Design/branding (blue/orange, clean, responsive, clear CTAs) | **Met for public site** | Brand tokens/colours/fonts ported; portal design pending |
| §12 Proposal questions (architecture, AI plan, integrations, costs, ownership) | **Partial** | Architecture/stack/one-platform/future-AI answered by the build + COOLIFY/SECURITY docs. Costs, timeline, integration feasibility detail, ownership terms **not yet written** — needed before client commitment |
| §13 Deliverables | **Partial** | Website ✅, architecture ✅, testing/deployment docs ✅. Portal/parent/tutor designs, dashboard prototype, AI demo, feasibility assessment, cost breakdown outstanding |

## Recommended order (per spec §13: prototype before full commitment)

1. **Ship slice 1** as Phase 1a: public website + enquiries + shop catalogue on Coolify.
2. **Slice 2:** accounts (4 roles) + student dashboard + platform links (Classroom/Meet etc.).
3. **Slice 3:** payments/checkout + parent views + progress basics.
4. **Slice 4:** Question bank + practice + progress. **Slice 5:** AI Study Assistant. **Slice 6:** AI marking, flashcards, planner.
5. **Slice 5:** reminder emails, self-hosted media/files, real catalogue + data migration.
6. Write the short proposal answers (§12 costs/timeline/ownership + §4 integration
   feasibility) once the slice-2 dashboard prototype exists.
