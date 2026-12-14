"use client";

// Change your own password while signed in.
import { useEffect, useState } from "react";
import Link from "next/link";
import { useRouter } from "next/navigation";
import { Loader2 } from "lucide-react";
import { Button } from "@/components/ui/button";
import { Input } from "@/components/ui/input";
import { Label } from "@/components/ui/label";
import { apiFetch, getToken } from "@/lib/auth";

const EMPTY = { current_password: "", new_password: "", confirm: "" };

export default function ChangePasswordPage() {
  const router = useRouter();
  const [form, setForm] = useState(EMPTY);
  const [error, setError] = useState("");
  const [done, setDone] = useState(false);
  const [pending, setPending] = useState(false);
  const set = (k) => (e) => setForm((f) => ({ ...f, [k]: e.target.value }));

  useEffect(() => {
    if (!getToken()) router.replace("/login");
  }, [router]);

  async function onSubmit(e) {
    e.preventDefault();
    setDone(false);
    if (form.new_password !== form.confirm) return setError("New passwords do not match.");
    setError("");
    setPending(true);
    try {
      const { current_password, new_password } = form;
      await apiFetch("/api/auth/change-password", { method: "POST", token: getToken(), body: { current_password, new_password } });
      setForm(EMPTY);
      setDone(true);
    } catch (err) {
      setError(err.message);
    } finally {
      setPending(false);
    }
  }

  return (
    <div className="mx-auto max-w-md px-5 py-16 md:py-24">
      <p className="eyebrow">Smart Learning Hub</p>
      <h1 className="mt-3 text-4xl">Change password</h1>
      <p className="mt-3 text-[15px] text-muted-foreground">
        <Link href="/portal" className="text-primary underline-offset-4 hover:underline">Back to portal</Link>
      </p>
      <form onSubmit={onSubmit} className="mt-8 space-y-5 rounded-[22px] border border-border bg-card p-7 shadow-[0_30px_80px_-40px_rgba(16,40,80,0.35)]">
        <div className="space-y-2">
          <Label htmlFor="cp-current">Current password</Label>
          <Input id="cp-current" type="password" autoComplete="current-password" required className="h-12" value={form.current_password} onChange={set("current_password")} />
        </div>
        <div className="space-y-2">
          <Label htmlFor="cp-new">New password (8+ characters)</Label>
          <Input id="cp-new" type="password" autoComplete="new-password" required minLength={8} className="h-12" value={form.new_password} onChange={set("new_password")} />
        </div>
        <div className="space-y-2">
          <Label htmlFor="cp-confirm">Confirm new password</Label>
          <Input id="cp-confirm" type="password" autoComplete="new-password" required minLength={8} className="h-12" value={form.confirm} onChange={set("confirm")} />
        </div>
        {error && <p className="text-sm text-destructive">{error}</p>}
        {done && <p className="text-sm text-green-700">Password changed.</p>}
        <Button type="submit" disabled={pending} className="h-12 w-full rounded-full">
          {pending && <Loader2 className="h-4 w-4 animate-spin" />} Change password
        </Button>
      </form>
    </div>
  );
}
