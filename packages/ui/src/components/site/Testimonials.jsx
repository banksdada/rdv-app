"use client";

import { Quote } from "lucide-react";
import Reveal from "@/components/site/Reveal";
import { TESTIMONIALS, ACHIEVEMENTS } from "@/lib/testimonials";

export default function Testimonials() {
  return (
    <section id="reviews" className="scroll-mt-20 bg-card">
      <div className="mx-auto max-w-7xl px-5 py-24 md:px-8 md:py-32">
        <Reveal>
          <p className="eyebrow">Success stories</p>
          <h2 className="mt-5 max-w-3xl text-4xl leading-[1.08] md:text-[3.25rem]">What families and students say</h2>
        </Reveal>
        <div className="mt-12 grid gap-5 md:grid-cols-3">
          {TESTIMONIALS.map((t, i) => (
            <Reveal key={i} delay={i * 0.08}>
              <figure className="flex h-full flex-col rounded-[22px] border border-border bg-background p-8">
                <Quote className="h-6 w-6 text-accent" strokeWidth={1.6} />
                <blockquote className="mt-5 flex-1 font-heading text-[1.2rem] leading-snug">{t.quote}</blockquote>
                <figcaption className="mt-6 border-t border-border pt-4 text-[13px]">
                  <span className="font-medium">{t.who}</span> <span className="text-muted-foreground">· {t.detail}</span>
                </figcaption>
              </figure>
            </Reveal>
          ))}
        </div>
        <div className="mt-10 grid gap-px overflow-hidden rounded-2xl border border-border bg-border md:grid-cols-3">
          {ACHIEVEMENTS.map((a) => (
            <div key={a.k} className="bg-primary p-7 text-primary-foreground">
              <p className="font-heading text-3xl text-accent">{a.k}</p>
              <p className="mt-2 text-[13.5px] text-white/75">{a.v}</p>
            </div>
          ))}
        </div>
      </div>
    </section>
  );
}