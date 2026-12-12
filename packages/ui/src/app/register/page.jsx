"use client";

import { useState } from "react";
import Link from "next/link";
import { useRouter } from "next/navigation";
import { Loader2 } from "lucide-react";
import { Button } from "@/components/ui/button";
import { Input } from "@/components/ui/input";
import { Label } from "@/components/ui/label";
import { apiFetch, setToken } from "@/lib/auth";
import { cn } from "@/lib/utils";

export default function RegisterPage() {
  const router = useRouter();
  const [form, setForm] = useState({ name: "", email: "", password: "", role: "parent" });
  const [error, setError] = useState("");
  const [pending, setPending] = useState(false);
  const set = (k) => (e) => setForm((f) => ({ ...f, [k]: e.target.value }));

  async function onSubmit(e) {
    e.preventDefault();
    setError("");
    setPending(true);
    try {
      const data = await apiFetch("/api/auth/register", { method: "POST", body: form });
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
      <h1 className="mt-3 text-4xl">Create your account</h1>
      <p className="mt-3 text-[15px] text-muted-foreground">
        Parents can link their child&apos;s student account from inside the portal.
      </p>
      <form onSubmit={onSubmit} className="mt-8 space-y-5 rounded-[22px] border border-border bg-card p-7 shadow-[0_30px_80px_-40px_rgba(16,40,80,0.35)]">
        <div className="space-y-2">
          <Label>I am a…</Label>
          <div className="flex gap-2">
            {[["parent", "Parent"], ["student", "Student"]].map(([value, label]) => (
              <button
                key={value}
                type="button"
                onClick={() => setForm((f) => ({ ...f, role: value }))}
                className={cn(
                  "h-11 flex-1 rounded-full border text-sm font-medium transition-colors",
                  form.role === value
                    ? "border-primary bg-primary text-primary-foreground"
                    : "border-border hover:border-primary/50"
                )}
              >
                {label}
              </button>
            ))}
          </div>
        </div>
        <div className="space-y-2">
          <Label htmlFor="rg-name">Full name</Label>
          <Input id="rg-name" required className="h-12" value={form.name} onChange={set("name")} />
        </div>
        <div className="space-y-2">
          <Label htmlFor="rg-email">Email</Label>
          <Input id="rg-email" type="email" required className="h-12" value={form.email} onChange={set("email")} />
        </div>
        <div className="space-y-2">
          <Label htmlFor="rg-password">Password (8+ characters)</Label>
          <Input id="rg-password" type="password" required minLength={8} className="h-12" value={form.password} onChange={set("password")} />
        </div>
        {error && <p className="text-sm text-destructive">{error}</p>}
        <Button type="submit" disabled={pending} className="h-12 w-full rounded-full">
          {pending && <Loader2 className="h-4 w-4 animate-spin" />} Create account
        </Button>
        <p className="text-center text-sm">
          Already have an account?{" "}
          <Link href="/login" className="text-primary underline-offset-4 hover:underline">Sign in</Link>
        </p>
      </form>
    </div>
  );
}
