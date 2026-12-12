export const metadata = {
  title: "Help | RDV Tutors",
  description: "How to use RDV Tutors — for parents, students, tutors and admins.",
};

const SECTIONS = [
  {
    id: "start",
    title: "Getting started",
    body: [
      "New to RDV? Send an enquiry from the home page (\"Book a taster session\") with the student's year group, subjects and preferred availability. We reply to arrange the first lesson.",
      "Already a family? Create an account on this site, then sign in. Students and parents both get their own login.",
      "Parents: after registering, open the portal and link your child's student account using their email. You can link more than one child.",
    ],
  },
  {
    id: "parents",
    title: "For parents",
    body: [
      "Child overview (portal → Child overview): your child's practice progress, upcoming lessons, attendance and AI-marked answers, with tutor notes where added.",
      "Lessons: request a lesson from the portal with the subject and preferred time. Your tutor confirms it and the lesson link appears in the portal.",
      "Payments: shop orders are paid by bank transfer. After ordering you get our bank details and a reference (like RDV-1A2B3C4D) — quote it exactly when you pay and we'll confirm receipt.",
      "Questions about progress or fees: email admin@rdvtutors.co.uk or call 0151 923 7723.",
    ],
  },
  {
    id: "students",
    title: "For students",
    body: [
      "Practice questions: choose your level, answer, and get instant feedback with an explanation. Your scores build up in My progress, including topics worth revisiting.",
      "AI Study Assistant: stuck between lessons? Ask for an explanation or a hint — it works step by step rather than just handing over answers. Everything it says is AI-generated, so check important points with your tutor.",
      "Mark my answer: photograph a written answer and get examiner-style feedback — what earned marks, what was missing, and a transcription. Tips: good light, the whole answer in frame, and type the question exactly as set.",
      "Flashcards: add your own cards, or paste approved learning material and let AI draft cards from it (check them before studying). Cards you know well come back less often; tricky ones return sooner.",
      "Revision planner: enter your exam date, subjects and minutes per day. Weak topics get extra sessions automatically.",
      "Your lesson links and learning platforms (Google Classroom, Seneca, Quizlet and more) are all on your portal dashboard.",
    ],
  },
  {
    id: "tutors",
    title: "For tutors",
    body: [
      "Tutor dashboard (portal → Tutor dashboard) is your home base:",
      "Lesson requests: confirm a family's request and paste the Google Meet link — it appears in their portal straight away. Mark attendance after the lesson.",
      "AI marking review: uploaded answers marked by AI wait here. Add a tutor note and mark reviewed; families see your note in their portal.",
      "Question builder: add practice questions by subject, level, board and topic (multiple choice or short answer) with the correct answer and an explanation students see after answering.",
      "Students list: see every student account with year group and subjects from their profile.",
      "New tutor accounts are created by an admin — ask admin@rdvtutors.co.uk if you need one.",
    ],
  },
  {
    id: "admins",
    title: "For admins",
    body: [
      "Day-to-day tools: the error log page (your admin path + /errors) shows every server error with its URL and trace; maintenance mode can close the site or make it read-only from the admin settings call (details in COOLIFY.md in the project repo).",
      "Shop: add products in the admin API, import your catalogue in bulk, and move orders from paid to fulfilled once bank payment lands (order references match the customer's bank reference).",
      "Enquiries: new website enquiries appear in the admin API list — check it daily and follow up by email/phone.",
      "Accounts: create tutor/admin accounts through the admin API; families and students register themselves.",
      "Reminders and backups run on schedules set in Coolify — see GO-LIVE.md in the repo. If the site misbehaves, check the error log page first, then the service logs in Coolify.",
    ],
  },
];

export default function HelpPage() {
  return (
    <div className="mx-auto max-w-3xl px-5 py-16 md:py-24">
      <p className="eyebrow">RDV Tutors help</p>
      <h1 className="mt-3 text-4xl">Help &amp; guides</h1>
      <nav className="mt-6 flex flex-wrap gap-2">
        {SECTIONS.map((s) => (
          <a
            key={s.id}
            href={`#${s.id}`}
            className="rounded-full border border-border px-4 py-2 text-sm hover:border-primary/50"
          >
            {s.title}
          </a>
        ))}
      </nav>
      {SECTIONS.map((s) => (
        <section key={s.id} id={s.id} className="mt-12 scroll-mt-24">
          <h2 className="text-2xl">{s.title}</h2>
          <div className="mt-3 space-y-3 text-[15px] leading-relaxed text-muted-foreground">
            {s.body.map((line, i) => (
              <p key={i}>{line}</p>
            ))}
          </div>
        </section>
      ))}
      <p className="mt-14 rounded-[18px] border border-border bg-card p-6 text-[15px] text-muted-foreground">
        Still stuck? Email <strong className="text-foreground">admin@rdvtutors.co.uk</strong> or call{" "}
        <strong className="text-foreground">0151 923 7723</strong>.
      </p>
    </div>
  );
}
