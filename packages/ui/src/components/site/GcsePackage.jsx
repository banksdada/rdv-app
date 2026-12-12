"use client";

import { Image } from "@/components/ui/image";
import Reveal from "@/components/site/Reveal";
import { MEDIA } from "@/lib/media";

export default function GcsePackage() {
  return (
    <Reveal>
      <div className="grid overflow-hidden rounded-[22px] border border-border bg-card md:grid-cols-2">
        <div className="relative min-h-[280px]">
          <Image src={MEDIA.maths} alt="Mathematics instruments on graph paper" className="absolute inset-0 h-full w-full" />
        </div>
        <div className="flex flex-col justify-center p-8 md:p-14">
          <p className="eyebrow">GCSE exam preparation</p>
          <h3 className="mt-5 text-3xl leading-tight md:text-4xl">Thousands of real GCSE questions, Foundation and Higher</h3>
          <p className="mt-5 text-[15px] leading-relaxed text-muted-foreground">
            Access to thousands of GCSE exam questions and resources, with a focus on how to answer six-mark questions and the Maths skills inside Science questions, so your child achieves the grades they expect in Maths and Science.
          </p>
          <div className="mt-8 grid grid-cols-2 gap-4 border-t border-border pt-6">
            <div><p className="font-heading text-2xl text-primary">6-mark</p><p className="text-[13px] text-muted-foreground">Extended answer technique</p></div>
            <div><p className="font-heading text-2xl text-primary">Maths in Science</p><p className="text-[13px] text-muted-foreground">Graphs and calculations</p></div>
          </div>
        </div>
      </div>
    </Reveal>
  );
}