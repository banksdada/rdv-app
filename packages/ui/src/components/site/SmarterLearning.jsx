"use client";

import { Check } from "lucide-react";
import Reveal from "@/components/site/Reveal";
import { MEDIA } from "@/lib/media";

const WHY = ["KS2, 11+, GCSE, A-Level & BTEC", "PhD tutors and GCSE examiners", "AI study support between lessons"];

export default function SmarterLearning() {
  return (
    <section className="relative overflow-hidden bg-primary text-primary-foreground">
      <video src={MEDIA.ambientVideo} autoPlay muted loop playsInline aria-hidden="true" className="absolute inset-0 h-full w-full object-cover opacity-40" />
      <div className="absolute inset-0 bg-gradient-to-b from-primary/80 via-primary/60 to-primary/90" />
      <div className="relative mx-auto max-w-7xl px-5 py-28 text-center md:px-8 md:py-40">
        <Reveal>
          <span className="inline-block rounded-full border border-white/20 bg-white/5 px-5 py-2 text-[13px] text-white/85 backdrop-blur">
            KS2 · KS3 · GCSE · A-Level · BTEC · 11+
          </span>
          <h2 className="mx-auto mt-8 max-w-4xl text-5xl leading-[1.04] md:text-7xl">
            Smarter Learning.<br /><span className="text-accent">Better Results.</span>
          </h2>
          <p className="mt-6 text-lg text-white/80">Learn with expert tutors.</p>
        </Reveal>
        <Reveal delay={0.1}>
          <h3 className="mt-16 text-2xl">Why choose RDV Tutors?</h3>
          <ul className="mx-auto mt-6 grid max-w-4xl gap-3 md:grid-cols-3">
            {WHY.map((w) => (
              <li key={w} className="flex items-center justify-center gap-3 rounded-2xl border border-white/15 bg-white/5 px-5 py-4 text-[14px] backdrop-blur">
                <Check className="h-4 w-4 shrink-0 text-accent" />{w}
              </li>
            ))}
          </ul>
        </Reveal>
      </div>
    </section>
  );
}