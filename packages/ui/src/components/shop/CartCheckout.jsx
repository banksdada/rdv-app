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
        Pay by bank transfer: place your order and we'll show our bank details with your order reference. Card payments are coming later.
      </p>
      <Button asChild className="w-full rounded-full"><Link href="/checkout"><Lock /> Order &amp; pay by bank transfer</Link></Button>
      <SheetClose asChild>
        <Button asChild variant="outline" className="w-full rounded-full">
          <Link href="/#enquire">Questions? Send an enquiry</Link>
        </Button>
      </SheetClose>
    </div>
  );
}