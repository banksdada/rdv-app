"use client";

import Link from "next/link";
import { ArrowRight } from "lucide-react";
import { Image } from "@/components/ui/image";
import { MEDIA } from "@/lib/media";

const TITLE = "Expert Teaching. Smarter Learning. Better Results.";

function RippleTitle() {
  let i = 0;
  return TITLE.split(" ").map((word, w) => (
    <span key={w}>
      {w > 0 && " "}
      <span className="inline-block whitespace-nowrap">
        {word.split("").map((ch) => <span key={i} className="hs5-letter" style={{ "--hs5-i": i++ }}>{ch}</span>)}
      </span>
    </span>
  ));
}

export default function HeroSection() {
  return (
    <section aria-label="Intro hero" className="relative overflow-hidden bg-background">
      <div className="hs5-inner mx-auto flex w-full max-w-7xl flex-col px-5 pt-16 md:px-8 md:pt-24">
        <div className="flex flex-col items-center text-center">
          <p className="eyebrow hs5-rise">PhD tutors · GCSE examiners · KS2 to A-Level</p>
          <h1 className="hs5-title hs5-rise mt-6 max-w-5xl text-foreground" style={{ animationDelay: ".05s" }}>
            <RippleTitle />
          </h1>
          <p className="hs5-rise mt-6 max-w-2xl text-[16px] leading-relaxed text-muted-foreground" style={{ animationDelay: ".18s" }}>
            Combining expert tutors, personalised teaching and AI-powered learning support to help students build confidence, improve academic performance and achieve their potential.
          </p>
          <div className="hs5-rise mt-8 flex flex-wrap items-center justify-center gap-3" style={{ animationDelay: ".3s" }}>
            <Link href="/#enquire" className="group inline-flex h-12 items-stretch overflow-hidden rounded-full border border-primary bg-primary text-primary-foreground transition-colors hover:border-accent hover:bg-accent">
              <span className="flex items-center px-6 text-sm font-medium tracking-wide">Enquire About Tuition</span>
              <span className="w-px bg-white/25" aria-hidden="true" />
              <span className="flex w-12 items-center justify-center" aria-hidden="true">
                <ArrowRight className="h-4 w-4 transition-transform group-hover:translate-x-0.5" />
              </span>
            </Link>
            <Link href="/#enquire" className="inline-flex h-12 items-center rounded-full border border-accent px-6 text-sm font-medium tracking-wide text-brass transition-colors hover:bg-accent hover:text-accent-foreground">
              Book a Taster Session
            </Link>
          </div>
          <p className="hs5-rise mt-6 text-sm text-muted-foreground" style={{ animationDelay: ".38s" }}>
            Already with us?{" "}
            <Link href="/login" className="font-medium text-primary underline-offset-4 hover:underline">Student login</Link>
            {" · "}
            <Link href="/login" className="font-medium text-primary underline-offset-4 hover:underline">Parent login</Link>
          </p>
        </div>

        <div className="hs5-gallery mt-12 grid grid-cols-3 gap-3 overflow-hidden md:mt-16 md:gap-4">
          <div className="min-w-0">
            <figure className="hs5-photo-frame hs5-rise-photo relative m-0 w-full overflow-hidden rounded-t-[18px] bg-primary" style={{ animationDelay: ".42s" }}>
              <Image src={MEDIA.tutor} alt="An RDV tutor teaching a lesson online" className="h-full w-full" focalPointY={0.3} />
            </figure>
          </div>
          <div className="hs5-photo--2 min-w-0">
            <figure className="hs5-photo-frame hs5-rise-photo relative m-0 w-full overflow-hidden rounded-t-[18px] bg-primary" style={{ animationDelay: ".54s" }}>
              <video src={MEDIA.heroVideo} autoPlay muted loop playsInline className="h-full w-full object-cover" aria-label="A student learning online with an RDV tutor" />
            </figure>
          </div>
          <div className="min-w-0">
            <figure className="hs5-photo-frame hs5-rise-photo relative m-0 w-full overflow-hidden rounded-t-[18px] bg-primary" style={{ animationDelay: ".66s" }}>
              <Image src={MEDIA.family} alt="A parent and student reviewing progress together" className="h-full w-full" focalPointY={0.35} />
            </figure>
          </div>
        </div>
      </div>
    </section>
  );
}