import Link from "next/link";

// Slice 1 placeholder. Real accounts (own auth on the API) land in slice 2;
// until then the live portal remains on Base44.
export const metadata = { title: "Sign in | RDV Tutors" };

export default function LoginPage() {
  return (
    <div className="mx-auto max-w-xl px-5 py-24 text-center md:py-32">
      <p className="eyebrow">Family portal</p>
      <h1 className="mt-3 text-4xl leading-tight">Sign-in is moving</h1>
      <p className="mt-4 text-[15px] text-muted-foreground">
        We&apos;re rebuilding the portal on our own platform. Accounts arrive in the next slice —
        current families can keep using the existing portal link from their welcome email.
      </p>
      <Link
        href="/#enquire"
        className="mt-8 inline-flex h-12 items-center rounded-full bg-primary px-7 text-sm font-medium text-primary-foreground transition-colors hover:bg-accent"
      >
        Book a taster session
      </Link>
    </div>
  );
}
