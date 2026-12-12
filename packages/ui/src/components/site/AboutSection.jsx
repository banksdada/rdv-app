"use client";

import Link from "next/link";
import { ArrowRight } from "lucide-react";
import { Image } from "@/components/ui/image";
import Reveal from "@/components/site/Reveal";
import { MEDIA } from "@/lib/media";

const PREP = ["End-of-year exams", "End of KS3", "End of Year 10", "GCSE", "A-Level"];

export default function AboutSection() {
  return (
    <section id="about" className="scroll-mt-20">
      <div className="mx-auto grid max-w-7xl items-center gap-14 px-5 py-24 md:px-8 md:py-32 lg:grid-cols-2 lg:gap-20">
        <Reveal className="relative">
          <div className="aspect-[4/5] overflow-hidden rounded-[22px] bg-primary">
            <Image src={MEDIA.tutor} alt="RDV tutor in a lesson" className="h-full w-full" focalPointY={0.3} />
          </div>
          <div className="absolute -bottom-6 right-4 max-w-[240px] rounded-2xl border border-border bg-card p-5 shadow-[0_20px_60px_-25px_rgba(12,22,49,0.35)] md:-right-8">
            <p className="font-heading text-3xl text-primary">10+ years</p>
            <p className="mt-1 text-[13px] leading-snug text-muted-foreground">of lecturing, teaching and marking GCSE exams</p>
          </div>
        </Reveal>
        <div>
          <Reveal><p className="eyebrow">About us</p></Reveal>
          <Reveal delay={0.05}>
            <h2 className="mt-5 text-4xl leading-[1.08] md:text-[3.25rem]">How we can best serve your child today</h2>
          </Reveal>
          <Reveal delay={0.1}>
            <div className="mt-8 space-y-5 text-[15px] leading-relaxed text-muted-foreground">
              <p>RDV Tutors started as private Maths and Science tuition in 2015 to support students from disadvantaged backgrounds and give back to the community. During lockdown our founder saw the attainment gap widen dramatically, so we moved online to support families and close that gap at an affordable price.</p>
              <p>Our tutors bring experience of marking GCSE exams and over 10 years of lecturing and teaching. Whether your child needs Maths, Combined Science, Physics, Chemistry or Biology, we help with homework, assessments and challenging topics, and we keep parents updated at regular intervals.</p>
            </div>
          </Reveal>
          <Reveal delay={0.15}>
            <p className="mt-8 text-[13px] font-medium text-foreground">We prepare students for</p>
            <div className="mt-3 flex flex-wrap gap-2">
              {PREP.map((p) => (
                <span key={p} className="rounded-full border border-border bg-card px-4 py-1.5 text-[13px] text-foreground/80">{p}</span>
              ))}
            </div>
            <Link href="/#enquire" className="group mt-10 inline-flex items-center gap-2 text-sm font-medium text-primary">
              <span className="border-b border-primary/30 pb-0.5 group-hover:border-primary">Contact Us Now</span>
              <ArrowRight className="h-4 w-4 transition-transform group-hover:translate-x-1" />
            </Link>
          </Reveal>
        </div>
      </div>
    </section>
  );
}