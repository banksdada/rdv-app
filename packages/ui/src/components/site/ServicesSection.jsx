"use client";

import Reveal from "@/components/site/Reveal";
import TuitionModels from "@/components/site/TuitionModels";
import GcsePackage from "@/components/site/GcsePackage";
import SubjectsGrid from "@/components/site/SubjectsGrid";

export default function ServicesSection() {
  return (
    <section id="services" className="scroll-mt-20 bg-secondary/60">
      <div className="mx-auto max-w-7xl space-y-24 px-5 py-24 md:px-8 md:py-32">
        <div>
          <Reveal>
            <p className="eyebrow">Tuition services</p>
            <h2 className="mt-5 text-4xl md:text-[3.25rem]">Two ways to learn with us</h2>
            <p className="mt-5 max-w-2xl text-[15px] leading-relaxed text-muted-foreground">
              Choose dedicated one-to-one teaching or a small expert-led group. Both include regular progress monitoring and access to the RDV Smart Learning Hub.
            </p>
          </Reveal>
          <div className="mt-12">
            <TuitionModels />
          </div>
        </div>
        <GcsePackage />
        <SubjectsGrid />
      </div>
    </section>
  );
}