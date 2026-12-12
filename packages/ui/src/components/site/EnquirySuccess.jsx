"use client";

import { CheckCircle2 } from "lucide-react";
import { Button } from "@/components/ui/button";

export default function EnquirySuccess({ name, type, onReset }) {
  return (
    <div className="flex h-full flex-col items-center justify-center rounded-[22px] border border-border bg-card p-12 text-center">
      <CheckCircle2 className="h-10 w-10 text-accent" strokeWidth={1.5} />
      <h3 className="mt-6 text-3xl">Thank you, {name.split(" ")[0]}</h3>
      <p className="mt-3 max-w-sm text-[15px] text-muted-foreground">
        {type === "Taster session"
          ? "Your taster request is with our team. We'll be in touch within two working days to arrange a time."
          : "Your enquiry is with our team. We'll be in touch within two working days about availability, subjects and fees."}
      </p>
      <Button variant="outline" className="mt-8 rounded-full" onClick={onReset}>Send another enquiry</Button>
    </div>
  );
}