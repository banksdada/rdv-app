import Link from "next/link";

export default function NotFound() {
  return (
    <div className="mx-auto max-w-xl px-5 py-24 text-center md:py-32">
      <p className="eyebrow">RDV Tutors</p>
      <h1 className="mt-3 text-4xl leading-tight">That page has left the classroom</h1>
      <p className="mt-4 text-[15px] text-muted-foreground">
        The page you&apos;re looking for doesn&apos;t exist — it may have moved, or the link was mistyped.
      </p>
      <div className="mt-8 flex flex-wrap justify-center gap-3">
        <Link
          href="/"
          className="inline-flex h-12 items-center rounded-full bg-primary px-7 text-sm font-medium text-primary-foreground transition-colors hover:bg-accent"
        >
          Back to home
        </Link>
        <Link
          href="/shop"
          className="inline-flex h-12 items-center rounded-full border border-primary/25 px-7 text-sm font-medium text-primary transition-colors hover:border-primary"
        >
          Visit the shop
        </Link>
      </div>
    </div>
  );
}
