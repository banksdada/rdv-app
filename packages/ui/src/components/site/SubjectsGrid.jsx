"use client";

import { Image } from "@/components/ui/image";
import Reveal from "@/components/site/Reveal";
import { MEDIA } from "@/lib/media";

const LEVELS = ["KS2", "11+ preparation", "KS3", "GCSE", "A-Level", "BTEC"];

const SUBJECTS = [
  { name: "Mathematics", img: MEDIA.maths, detail: "KS2 to A-Level, 11+ and GCSE Foundation & Higher" },
  { name: "Sciences", img: MEDIA.science, detail: "Biology, Chemistry, Physics and Combined Science" },
  { name: "English", img: MEDIA.english, detail: "Language and Literature, reading and written expression" },
];

export default function SubjectsGrid() {
  return (
    <div id="subjects" className="scroll-mt-24">
      <h3 className="text-3xl md:text-4xl">Subjects and academic levels</h3>
      <div className="mt-5 flex flex-wrap gap-2">
        {LEVELS.map((l) => (
          <span key={l} className="rounded-full border border-border bg-card px-4 py-1.5 text-[13px] font-medium text-primary">{l}</span>
        ))}
      </div>
      <div className="mt-8 grid gap-5 md:grid-cols-3">
        {SUBJECTS.map((s, i) => (
          <Reveal key={s.name} delay={i * 0.08}>
            <div className="group relative aspect-[4/5] overflow-hidden rounded-[22px] bg-primary">
              <Image src={s.img} alt={s.name} className="absolute inset-0 h-full w-full transition-transform duration-[1.2s] group-hover:scale-105" />
              <div className="absolute inset-0 bg-gradient-to-t from-primary/90 via-primary/25 to-transparent" />
              <div className="absolute inset-x-0 bottom-0 p-7 text-white">
                <h4 className="text-3xl">{s.name}</h4>
                <p className="mt-2 text-[13.5px] leading-snug text-white/80">{s.detail}</p>
              </div>
            </div>
          </Reveal>
        ))}
      </div>
    </div>
  );
}