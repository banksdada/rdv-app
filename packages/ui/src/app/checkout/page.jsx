"use client";

import { useState } from "react";
import Link from "next/link";
import { Loader2 } from "lucide-react";
import { Button } from "@/components/ui/button";
import { Input } from "@/components/ui/input";
import { Label } from "@/components/ui/label";
import { useCart } from "@/lib/CartContext";
import { fmtGBP } from "@/lib/format";
import { apiFetch, getToken } from "@/lib/auth";

export default function CheckoutPage() {
  const { items, total, clear } = useCart();
  const [form, setForm] = useState({ name: "", email: "", phone: "" });
  const [error, setError] = useState("");
  const [pending, setPending] = useState(false);
  const [placed, setPlaced] = useState(null); // {order, payment_instructions}
  const [cardProblem, setCardProblem] = useState("");
  const set = (k) => (e) => setForm((f) => ({ ...f, [k]: e.target.value }));

  async function onSubmit(e) {
    e.preventDefault();
    setError("");
    setPending(true);
    try {
      const data = await apiFetch("/api/orders", {
        method: "POST",
        token: getToken() || undefined,
        body: { ...form, items: items.map((i) => ({ product_id: i.id, qty: i.qty })) },
      });
      setPlaced(data);
      clear();
    } catch (err) {
      setError(err.message);
    } finally {
      setPending(false);
    }
  }

  if (placed) {
    const { order, payment_instructions: ins } = placed;
    return (
      <div className="mx-auto max-w-xl px-5 py-16 md:py-24">
        <p className="eyebrow">Order placed</p>
        <h1 className="mt-3 text-4xl">Thank you — one step left</h1>
        <div className="mt-8 space-y-4 rounded-[22px] border border-border bg-card p-7 text-[15px]">
          <p>
            Order <strong>{order.reference}</strong> · {fmtGBP(order.total_pence / 100)} · {order.items.length} item(s)
          </p>
          {ins.configured ? (
            <>
              <p>Please pay by bank transfer using these details:</p>
              <dl className="space-y-1 rounded-xl bg-secondary p-4">
                <div className="flex justify-between"><dt className="text-muted-foreground">Sort code</dt><dd className="font-medium">{ins.sort_code}</dd></div>
                <div className="flex justify-between"><dt className="text-muted-foreground">Account name</dt><dd className="font-medium">{ins.account_name}</dd></div>
                <div className="flex justify-between"><dt className="text-muted-foreground">Account number</dt><dd className="font-medium">{ins.account_number}</dd></div>
                <div className="flex justify-between"><dt className="text-muted-foreground">Your reference</dt><dd className="font-medium">{ins.reference}</dd></div>
                <div className="flex justify-between"><dt className="text-muted-foreground">Amount</dt><dd className="font-medium">{fmtGBP(ins.amount_pence / 100)}</dd></div>
              </dl>
              <p className="text-muted-foreground">
                We&apos;ll confirm your payment and dispatch your order. Keep your reference — it&apos;s how we match your payment.
              </p>
            </>
          ) : (
            <p>{ins.note}</p>
          )}
          <div className="flex flex-wrap gap-3">
            <Link href="/shop" className="inline-block text-primary underline-offset-4 hover:underline">Continue shopping</Link>
            <button
              type="button"
              onClick={async () => {
                try {
                  const res = await fetch(`/api/orders/${order.id}/checkout-session`, { method: "POST" });
                  const data = await res.json().catch(() => ({}));
                  if (!res.ok) throw new Error(data.detail || "Card payments are not available yet — bank transfer above still works.");
                  window.location.href = data.checkout_url;
                } catch (err) {
                  setCardProblem(err.message);
                }
              }}
              className="text-primary underline-offset-4 hover:underline"
            >
              Prefer to pay by card instead?
            </button>
          </div>
          {cardProblem && <p className="mt-3 text-sm text-destructive">{cardProblem}</p>}
        </div>
      </div>
    );
  }

  return (
    <div className="mx-auto max-w-xl px-5 py-16 md:py-24">
      <p className="eyebrow">RDV Tutors shop</p>
      <h1 className="mt-3 text-4xl">Checkout</h1>
      {items.length === 0 ? (
        <p className="mt-6 text-[15px] text-muted-foreground">
          Your basket is empty.{" "}
          <Link href="/shop" className="text-primary underline-offset-4 hover:underline">Browse the shop</Link>
        </p>
      ) : (
        <>
          <div className="mt-8 rounded-[18px] border border-border bg-card p-6">
            {items.map((i) => (
              <p key={i.id} className="flex justify-between py-1 text-[15px]">
                <span>{i.name} × {i.qty}</span>
                <span>{fmtGBP(((i.price_pence || 0) * i.qty) / 100)}</span>
              </p>
            ))}
            <p className="mt-3 flex justify-between border-t border-border pt-3 font-medium">
              <span>Total</span><span>{fmtGBP(total)}</span>
            </p>
          </div>
          <form onSubmit={onSubmit} className="mt-6 space-y-5 rounded-[22px] border border-border bg-card p-7 shadow-[0_30px_80px_-40px_rgba(16,40,80,0.35)]">
            <div className="space-y-2">
              <Label htmlFor="co-name">Your name</Label>
              <Input id="co-name" required className="h-12" value={form.name} onChange={set("name")} />
            </div>
            <div className="space-y-2">
              <Label htmlFor="co-email">Email</Label>
              <Input id="co-email" type="email" required className="h-12" value={form.email} onChange={set("email")} />
            </div>
            <div className="space-y-2">
              <Label htmlFor="co-phone">Phone (optional)</Label>
              <Input id="co-phone" type="tel" className="h-12" value={form.phone} onChange={set("phone")} />
            </div>
            {error && <p className="text-sm text-destructive">{error}</p>}
            <Button type="submit" disabled={pending} className="h-12 w-full rounded-full">
              {pending && <Loader2 className="h-4 w-4 animate-spin" />} Place order — pay by bank transfer
            </Button>
            <p className="text-center text-[13px] text-muted-foreground">
              You&apos;ll get our bank details and an order reference on the next screen. We confirm payment manually, usually same day.
            </p>
          </form>
        </>
      )}
    </div>
  );
}
