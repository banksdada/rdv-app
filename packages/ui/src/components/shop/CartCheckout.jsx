"use client";

import Link from "next/link";
import { Lock } from "lucide-react";
import { SheetClose } from "@/components/ui/sheet";
import { Button } from "@/components/ui/button";
import { fmtGBP } from "@/lib/format";

// Online payment is connected later; until then the basket points to an enquiry.
export default function CartCheckout({ total }) {
  return (
    <div className="space-y-4 border-t border-border pt-5">
      <div className="flex items-baseline justify-between">
        <span className="text-sm text-muted-foreground">Total</span>
        <span className="font-heading text-3xl text-primary">{fmtGBP(total)}</span>
      </div>
      <p className="rounded-xl bg-secondary px-4 py-3 text-[13px] text-secondary-foreground">
        Secure online checkout is being set up. To order now, send us an enquiry with your basket and we'll arrange payment.
      </p>
      <Button disabled className="w-full rounded-full"><Lock /> Checkout coming soon</Button>
      <SheetClose asChild>
        <Button asChild variant="outline" className="w-full rounded-full">
          <Link href="/#enquire">Order through an enquiry</Link>
        </Button>
      </SheetClose>
    </div>
  );
}