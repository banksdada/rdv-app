"use client";

import Link from "next/link";
import { Sparkles, Target, LineChart, LayoutGrid } from "lucide-react";
import Reveal from "@/components/site/Reveal";

const FEATURES = [
  { icon: Sparkles, title: "RDV AI Study Assistant", text: "Help between lessons: step-by-step explanations, hints rather than answers, and follow-up questions aligned to the UK curriculum." },
  { icon: Target, title: "Exam practice", text: "GCSE-style questions and end-of-topic tests with instant feedback and explanations." },
  { icon: LineChart, title: "My Progress", text: "Topic-by-topic scores that show strengths and exactly where to focus next." },
  { icon: LayoutGrid, title: "Everything in one place", text: "Lesson links, Google Classroom, Seneca, Quizlet, Wayground and Whiteboard.fi from one dashboard." },
];

export default function PortalShowcase() {
  return (
    <section id="portal" className="scroll-mt-20">
      <div className="mx-auto max-w-7xl px-5 py-24 md:px-8 md:py-32">
        <div className="grid gap-10 lg:grid-cols-[1fr_1.4fr] lg:gap-20">
          <Reveal>
            <p className="eyebrow">RDV Smart Learning Hub</p>
            <h2 className="mt-5 text-4xl leading-[1.08] md:text-[3.25rem]">Expert teaching in lessons. Intelligent support between them.</h2>
            <p className="mt-6 text-[15px] leading-relaxed text-muted-foreground">
              A personal learning space for every RDV student, with clear progress insights for parents.
            </p>
            <div className="mt-8 flex flex-wrap gap-3">
              <Link href="/login" className="inline-flex h-12 items-center rounded-full bg-primary px-7 text-sm font-medium text-primary-foreground transition-colors hover:bg-accent">Student login</Link>
              <Link href="/login" className="inline-flex h-12 items-center rounded-full border border-primary/25 px-7 text-sm font-medium text-primary transition-colors hover:border-primary">Parent login</Link>
            </div>
          </Reveal>
          <div className="grid gap-px overflow-hidden rounded-[22px] border border-border bg-border sm:grid-cols-2">
            {FEATURES.map((f, i) => (
              <Reveal key={f.title} delay={i * 0.06} className="bg-card">
                <div className="h-full p-8">
                  <f.icon className="h-6 w-6 text-accent" strokeWidth={1.5} />
                  <h3 className="mt-6 text-2xl">{f.title}</h3>
                  <p className="mt-3 text-[14px] leading-relaxed text-muted-foreground">{f.text}</p>
                </div>
              </Reveal>
            ))}
          </div>
        </div>
      </div>
    </section>
  );
}