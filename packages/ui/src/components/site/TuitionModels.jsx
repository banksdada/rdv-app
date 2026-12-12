"use client";

import Link from "next/link";
import { Check, User, Users } from "lucide-react";
import Reveal from "@/components/site/Reveal";

const MODELS = [
  {
    icon: User,
    name: "One-to-one tuition",
    tag: "Individual attention",
    text: "Teaching tailored to your child's academic ability, learning needs, strengths and weaknesses, targets and exam requirements.",
    points: ["A programme built around one student", "Pace and content set by their targets", "Regular progress monitoring and parent updates", "Exam technique for their specific papers"],
  },
  {
    icon: Users,
    name: "Group tuition",
    tag: "Small, structured groups",
    text: "Expert-led small-group lessons that combine collaborative learning with individual progress monitoring.",
    points: ["Structured, expert-led teaching", "Collaborative learning with peers", "Topic-based assessments and exam preparation", "Each student's progress tracked individually"],
  },
];

export default function TuitionModels() {
  return (
    <div>
      <div className="grid gap-5 md:grid-cols-2">
        {MODELS.map((m, i) => (
          <Reveal key={m.name} delay={i * 0.08}>
            <div className="h-full rounded-[22px] border border-border bg-card p-8 md:p-10">
              <div className="flex items-center gap-3">
                <span className="grid h-11 w-11 place-items-center rounded-full bg-accent/10"><m.icon className="h-5 w-5 text-accent" strokeWidth={1.8} /></span>
                <p className="eyebrow">{m.tag}</p>
              </div>
              <h4 className="mt-6 text-3xl">{m.name}</h4>
              <p className="mt-3 text-[15px] leading-relaxed text-muted-foreground">{m.text}</p>
              <ul className="mt-6 space-y-3 border-t border-border pt-6">
                {m.points.map((p) => (
                  <li key={p} className="flex gap-3 text-[14px]"><Check className="mt-0.5 h-4 w-4 shrink-0 text-accent" />{p}</li>
                ))}
              </ul>
            </div>
          </Reveal>
        ))}
      </div>
      <Reveal>
        <div className="mt-6 flex flex-col items-start justify-between gap-4 rounded-[22px] bg-primary p-7 text-primary-foreground md:flex-row md:items-center md:p-8">
          <p className="text-[15px] text-white/85">Not sure which suits your child? Ask us about availability, subjects and fees.</p>
          <Link href="/#enquire" className="inline-flex h-11 shrink-0 items-center rounded-full bg-accent px-6 text-sm font-medium text-accent-foreground transition-opacity hover:opacity-90">
            Enquire about tuition
          </Link>
        </div>
      </Reveal>
    </div>
  );
}