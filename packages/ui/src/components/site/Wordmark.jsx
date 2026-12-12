"use client";

import Link from "next/link";
import { Image } from "@/components/ui/image";
import { cn } from "@/lib/utils";
import { MEDIA } from "@/lib/media";

// Transparent logo. On dark surfaces (`light`) it sits on a small ivory tile so the black lettering stays readable.
export default function Wordmark({ light = false, className }) {
  return (
    <Link href="/" className={cn("inline-flex shrink-0 items-center", className)} aria-label="RDV Tutors home">
      <span className={cn("block", light && "rounded-full bg-background p-1")}>
        <Image
          src={MEDIA.logo}
          alt="RDV Tutors – Bringing learning to every home"
          fittingType="fit"
          className="block h-14 w-14 sm:h-16 sm:w-16"
        />
      </span>
    </Link>
  );
}