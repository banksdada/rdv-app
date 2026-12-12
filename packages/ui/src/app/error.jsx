"use client";

import Link from "next/link";

// Item 2: visitors get a friendly page in RDV's design, never a stack trace.
export default function ErrorPage({ error, reset }) {
  return (
    <div className="mx-auto max-w-xl px-5 py-24 text-center md:py-32">
      <p className="eyebrow">RDV Tutors</p>
      <h1 className="mt-3 text-4xl leading-tight">Something went wrong on our side</h1>
      <p className="mt-4 text-[15px] text-muted-foreground">
        Sorry about that — we&apos;ve logged the problem and will look into it.
        {error?.digest ? ` Reference: ${error.digest}.` : ""}
      </p>
      <div className="mt-8 flex flex-wrap justify-center gap-3">
        <button
          onClick={() => reset()}
          className="inline-flex h-12 items-center rounded-full bg-primary px-7 text-sm font-medium text-primary-foreground transition-colors hover:bg-accent"
        >
          Try again
        </button>
        <Link
          href="/"
          className="inline-flex h-12 items-center rounded-full border border-primary/25 px-7 text-sm font-medium text-primary transition-colors hover:border-primary"
        >
          Back to home
        </Link>
      </div>
    </div>
  );
}
