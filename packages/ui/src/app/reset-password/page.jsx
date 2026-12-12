"use client";

import { Suspense, useState } from "react";
import Link from "next/link";
import { useSearchParams } from "next/navigation";
import { Loader2 } from "lucide-react";
import { Button } from "@/components/ui/button";
import { Input } from "@/components/ui/input";
import { Label } from "@/components/ui/label";
import { apiFetch } from "@/lib/auth";

function ResetForm() {
  const token = useSearchParams().get("token") || "";
  const [password, setPassword] = useState("");
  const [confirm, setConfirm] = useState("");
  const [error, setError] = useState("");
  const [done, setDone] = useState(false);
  const [pending, setPending] = useState(false);

  async function onSubmit(e) {
    e.preventDefault();
    if (password !== confirm) return setError("Passwords do not match.");
    setError("");
    setPending(true);
    try {
      await apiFetch("/api/auth/reset-password", { method: "POST", body: { token, password } });
      setDone(true);
    } catch (err) {
      setError(err.message);
    } finally {
      setPending(false);
    }
  }

  if (done) {
    return (
      <div className="mt-8 rounded-[22px] border border-border bg-card p-7 text-[15px] text-muted-foreground">
        Password changed.{" "}
        <Link href="/login" className="text-primary underline-offset-4 hover:underline">Sign in with your new password</Link>
      </div>
    );
  }
  return (
    <form onSubmit={onSubmit} className="mt-8 space-y-5 rounded-[22px] border border-border bg-card p-7 shadow-[0_30px_80px_-40px_rgba(16,40,80,0.35)]">
      <div className="space-y-2">
        <Label htmlFor="rp-password">New password (8+ characters)</Label>
        <Input id="rp-password" type="password" required minLength={8} className="h-12" value={password} onChange={(e) => setPassword(e.target.value)} />
      </div>
      <div className="space-y-2">
        <Label htmlFor="rp-confirm">Confirm new password</Label>
        <Input id="rp-confirm" type="password" required minLength={8} className="h-12" value={confirm} onChange={(e) => setConfirm(e.target.value)} />
      </div>
      {error && <p className="text-sm text-destructive">{error}</p>}
      <Button type="submit" disabled={pending || !token} className="h-12 w-full rounded-full">
        {pending && <Loader2 className="h-4 w-4 animate-spin" />} Set new password
      </Button>
      {!token && <p className="text-sm text-muted-foreground">This page needs a reset link from your email.</p>}
    </form>
  );
}

export default function ResetPasswordPage() {
  return (
    <div className="mx-auto max-w-md px-5 py-16 md:py-24">
      <p className="eyebrow">Smart Learning Hub</p>
      <h1 className="mt-3 text-4xl">Set a new password</h1>
      <Suspense fallback={null}>
        <ResetForm />
      </Suspense>
    </div>
  );
}
