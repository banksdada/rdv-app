"use client";

import { Image } from "@/components/ui/image";
import Reveal from "@/components/site/Reveal";
import EnquiryForm from "@/components/site/EnquiryForm";
import { MEDIA, CONTACT } from "@/lib/media";

export default function TasterSection() {
  return (
    <section id="enquire" className="scroll-mt-20 bg-secondary/60">
      <div className="mx-auto grid max-w-7xl gap-12 px-5 py-24 md:px-8 md:py-32 lg:grid-cols-[1fr_1.15fr] lg:gap-16">
        <Reveal>
          <p className="eyebrow">Enquiries & taster sessions</p>
          <h2 className="mt-5 text-4xl leading-[1.08] md:text-[3.25rem]">Tell us about your child</h2>
          <p className="mt-6 text-[15px] leading-relaxed text-muted-foreground">
            Enquire about one-to-one or group tuition, or book a taster session. We'll reply with availability, subjects and fees, and arrange a time that suits your family.
          </p>
          <div className="mt-10 hidden aspect-[5/4] overflow-hidden rounded-[22px] lg:block">
            <Image src={MEDIA.science} alt="Science equipment" className="h-full w-full" />
          </div>
          <p className="mt-8 text-sm text-muted-foreground">
            Prefer to talk? Call <a href={CONTACT.phoneHref} className="text-foreground underline-offset-4 hover:underline">{CONTACT.phone}</a> or email{" "}
            <a href={`mailto:${CONTACT.email}`} className="text-foreground underline-offset-4 hover:underline">{CONTACT.email}</a>
          </p>
        </Reveal>
        <Reveal delay={0.1}>
          <EnquiryForm />
        </Reveal>
      </div>
    </section>
  );
}