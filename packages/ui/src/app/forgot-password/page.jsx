"use client";

import { useState } from "react";
import Link from "next/link";
import { Loader2 } from "lucide-react";
import { Button } from "@/components/ui/button";
import { Input } from "@/components/ui/input";
import { Label } from "@/components/ui/label";
import { apiFetch } from "@/lib/auth";

export default function ForgotPasswordPage() {
  const [email, setEmail] = useState("");
  const [sent, setSent] = useState(false);
  const [pending, setPending] = useState(false);

  async function onSubmit(e) {
    e.preventDefault();
    setPending(true);
    try {
      await apiFetch("/api/auth/forgot-password", { method: "POST", body: { email } });
    } catch {
      // Response is intentionally generic; show the same message either way.
    } finally {
      setSent(true);
      setPending(false);
    }
  }

  return (
    <div className="mx-auto max-w-md px-5 py-16 md:py-24">
      <p className="eyebrow">Smart Learning Hub</p>
      <h1 className="mt-3 text-4xl">Forgot password?</h1>
      {sent ? (
        <div className="mt-8 rounded-[22px] border border-border bg-card p-7 text-[15px] text-muted-foreground">
          If an account exists for {email}, a reset link is on its way. It expires within the hour.{" "}
          <Link href="/login" className="text-primary underline-offset-4 hover:underline">Back to sign in</Link>
        </div>
      ) : (
        <form onSubmit={onSubmit} className="mt-8 space-y-5 rounded-[22px] border border-border bg-card p-7 shadow-[0_30px_80px_-40px_rgba(16,40,80,0.35)]">
          <div className="space-y-2">
            <Label htmlFor="fp-email">Email</Label>
            <Input id="fp-email" type="email" required className="h-12" value={email} onChange={(e) => setEmail(e.target.value)} />
          </div>
          <Button type="submit" disabled={pending} className="h-12 w-full rounded-full">
            {pending && <Loader2 className="h-4 w-4 animate-spin" />} Send reset link
          </Button>
        </form>
      )}
    </div>
  );
}
