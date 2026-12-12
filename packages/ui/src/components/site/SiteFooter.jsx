"use client";

import Link from "next/link";
import { Mail, Phone } from "lucide-react";
import Wordmark from "@/components/site/Wordmark";
import { CONTACT } from "@/lib/media";

export default function SiteFooter() {
  return (
    <footer className="bg-primary text-primary-foreground">
      <div className="mx-auto grid max-w-7xl gap-12 px-5 py-16 md:grid-cols-[1.4fr_1fr_1fr] md:px-8">
        <div>
          <Wordmark light />
          <p className="mt-6 max-w-sm text-sm leading-relaxed text-white/60">
            Outstanding English, Maths and Science tuition from KS2 to KS5, taught online by PhD-qualified GCSE examiners.
          </p>
        </div>
        <div>
          <p className="text-[11px] uppercase tracking-[0.22em] text-white/50">Explore</p>
          <ul className="mt-5 space-y-3 text-sm text-white/80">
            <li><Link href="/#about" className="hover:text-white">About us</Link></li>
            <li><Link href="/#services" className="hover:text-white">Our services</Link></li>
            <li><Link href="/#enquire" className="hover:text-white">Book a taster session</Link></li>
            <li><Link href="/login" className="hover:text-white">Family portal</Link></li>
          </ul>
        </div>
        <div>
          <p className="text-[11px] uppercase tracking-[0.22em] text-white/50">Contact</p>
          <ul className="mt-5 space-y-3 text-sm text-white/80">
            <li><a href={CONTACT.phoneHref} className="flex items-center gap-2 hover:text-white"><Phone className="h-4 w-4" />{CONTACT.phone}</a></li>
            <li><a href={`mailto:${CONTACT.email}`} className="flex items-center gap-2 hover:text-white"><Mail className="h-4 w-4" />{CONTACT.email}</a></li>
            <li><Link href="/privacy" className="hover:text-white">Privacy notice</Link></li>
            <li><Link href="/help" className="hover:text-white">Help &amp; guides</Link></li>
          </ul>
        </div>
      </div>
      <div className="border-t border-white/10">
        <p className="mx-auto max-w-7xl px-5 py-6 text-xs text-white/45 md:px-8">© 2026 RDV Tutors. All rights reserved.</p>
      </div>
    </footer>
  );
}