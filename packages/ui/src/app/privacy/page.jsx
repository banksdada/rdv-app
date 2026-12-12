export const metadata = {
  title: "Privacy | RDV Tutors",
  description: "What personal data RDV Tutors collects, why, and your rights.",
};

export default function PrivacyPage() {
  return (
    <div className="mx-auto max-w-3xl px-5 py-16 md:py-24">
      <p className="eyebrow">RDV Tutors</p>
      <h1 className="mt-3 text-4xl">Privacy notice</h1>
      <div className="mt-8 space-y-6 text-[15px] leading-relaxed text-muted-foreground">
        <p>
          <strong className="text-foreground">Who we are.</strong> RDV Tutors (admin@rdvtutors.co.uk,
          0151 923 7723) provides online tuition. This notice explains what personal data our
          website and learning portal collect and why.
        </p>
        <p>
          <strong className="text-foreground">What we collect.</strong> Enquiry details (parent/guardian
          and student names, email, phone, year group, subjects, availability and learning needs);
          account details (name, email, role); lesson bookings and attendance; practice answers and
          progress; photos of written answers uploaded for marking; orders and payment records.
          We do not collect payment card numbers — card payments are processed by our payment
          provider, and bank transfers show only the details you send us.
        </p>
        <p>
          <strong className="text-foreground">Why.</strong> To arrange and deliver tuition, support
          learning (including AI study help and marking, always labelled as AI-generated and
          reviewable by a tutor), fulfil orders, and meet legal obligations. Children&apos;s data is
          only used for their education, with parental oversight through linked accounts.
        </p>
        <p>
          <strong className="text-foreground">Retention.</strong> Enquiry and account data are kept
          while you use RDV Tutors and for a reasonable period afterwards for records; uploaded
          answer photos are kept as part of your learning record. You can ask us to delete your
          data sooner — contact us at the email above.
        </p>
        <p>
          <strong className="text-foreground">Your rights.</strong> You may request access, correction,
          deletion, or a copy of your data, and you may object to particular uses. We respond within
          one month. You may also complain to the ICO (ico.org.uk).
        </p>
        <p>
          <strong className="text-foreground">Security.</strong> Passwords are hashed, access is
          role-based, and data is backed up off-server. No system is perfectly secure; please use a
          unique password for your RDV account.
        </p>
      </div>
    </div>
  );
}
