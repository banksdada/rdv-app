"use client";

import { useState } from "react";
import Link from "next/link";
import { useRouter } from "next/navigation";
import { Loader2 } from "lucide-react";
import { Button } from "@/components/ui/button";
import { Input } from "@/components/ui/input";
import { Label } from "@/components/ui/label";
import { apiFetch, setToken } from "@/lib/auth";

export default function LoginPage() {
  const router = useRouter();
  const [form, setForm] = useState({ email: "", password: "" });
  const [error, setError] = useState("");
  const [pending, setPending] = useState(false);
  const set = (k) => (e) => setForm((f) => ({ ...f, [k]: e.target.value }));

  async function onSubmit(e) {
    e.preventDefault();
    setError("");
    setPending(true);
    try {
      const data = await apiFetch("/api/auth/login", { method: "POST", body: form });
      setToken(data.access_token);
      router.push("/portal");
    } catch (err) {
      setError(err.message);
    } finally {
      setPending(false);
    }
  }

  return (
    <div className="mx-auto max-w-md px-5 py-16 md:py-24">
      <p className="eyebrow">Smart Learning Hub</p>
      <h1 className="mt-3 text-4xl">Sign in</h1>
      <form onSubmit={onSubmit} className="mt-8 space-y-5 rounded-[22px] border border-border bg-card p-7 shadow-[0_30px_80px_-40px_rgba(16,40,80,0.35)]">
        <div className="space-y-2">
          <Label htmlFor="li-email">Email</Label>
          <Input id="li-email" type="email" required className="h-12" value={form.email} onChange={set("email")} />
        </div>
        <div className="space-y-2">
          <Label htmlFor="li-password">Password</Label>
          <Input id="li-password" type="password" required className="h-12" value={form.password} onChange={set("password")} />
        </div>
        {error && <p className="text-sm text-destructive">{error}</p>}
        <Button type="submit" disabled={pending} className="h-12 w-full rounded-full">
          {pending && <Loader2 className="h-4 w-4 animate-spin" />} Sign in
        </Button>
        <div className="flex justify-between text-sm">
          <Link href="/forgot-password" className="text-primary underline-offset-4 hover:underline">Forgot password?</Link>
          <Link href="/register" className="text-primary underline-offset-4 hover:underline">Create an account</Link>
        </div>
      </form>
    </div>
  );
}
