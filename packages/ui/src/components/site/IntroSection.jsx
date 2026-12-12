"use client";

import Reveal from "@/components/site/Reveal";

const FACTS = [
  { k: "Ph.D", v: "Every tutor holds a doctorate" },
  { k: "GCSE", v: "Examiners who know the mark scheme" },
  { k: "60–120", v: "Minutes per lesson, set to your child" },
  { k: "2015", v: "Supporting families since" },
];

export default function IntroSection() {
  return (
    <section className="border-t border-border/70 bg-card">
      <div className="mx-auto max-w-7xl px-5 py-24 md:px-8 md:py-32">
        <Reveal>
          <p className="max-w-4xl font-heading text-[1.65rem] leading-[1.35] text-foreground md:text-[2.25rem]">
            At RDV Tutors, our tutors are Ph.D holders who are passionate about tailored learning programmes that suit your child's Maths and Science needs from KS3 to KS5 and beyond.
          </p>
        </Reveal>
        <div className="mt-14 grid gap-10 text-[15px] leading-relaxed text-muted-foreground md:grid-cols-3">
          <Reveal delay={0.05}>
            <p>We provide affordable and exceptional individual and group online tuition using education technology that allows us to give instant feedback to our students.</p>
          </Reveal>
          <Reveal delay={0.12}>
            <p>Being GCSE examiners, we use GCSE paper questions, quizzes and deep questioning every lesson to engage, stretch and challenge. End-of-topic tests mirror school tests, especially 6-mark questions and graph extrapolation, so we can analyse topic by topic and add support where needed.</p>
          </Reveal>
          <Reveal delay={0.19}>
            <p>One lesson lasts 60–120 minutes depending on the class and your child's needs. Our lessons are well-planned, thorough and structured; most of our students attend independent and grammar schools. Improving grades and confidence is our pride.</p>
          </Reveal>
        </div>
        <div className="mt-20 grid grid-cols-2 gap-px overflow-hidden rounded-2xl border border-border bg-border md:grid-cols-4">
          {FACTS.map((f) => (
            <div key={f.k} className="bg-card p-6 md:p-8">
              <p className="font-heading text-4xl text-primary md:text-5xl">{f.k}</p>
              <p className="mt-3 text-[13px] leading-snug text-muted-foreground">{f.v}</p>
            </div>
          ))}
        </div>
      </div>
    </section>
  );
}