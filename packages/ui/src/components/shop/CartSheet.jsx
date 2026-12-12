"use client";

import { ShoppingBag } from "lucide-react";
import { Sheet, SheetContent, SheetTitle, SheetTrigger } from "@/components/ui/sheet";
import { Button } from "@/components/ui/button";
import { useCart } from "@/lib/CartContext";
import CartLine from "@/components/shop/CartLine";
import CartCheckout from "@/components/shop/CartCheckout";

export default function CartSheet() {
  const { items, setQty, count, total } = useCart();
  return (
    <Sheet>
      <SheetTrigger asChild>
        <Button variant="ghost" size="icon" className="relative rounded-full" aria-label="Open basket">
          <ShoppingBag className="h-5 w-5" />
          {count > 0 && (
            <span className="absolute -right-0.5 -top-0.5 grid h-5 min-w-[1.25rem] place-items-center rounded-full bg-accent px-1 text-[11px] font-semibold text-accent-foreground">{count}</span>
          )}
        </Button>
      </SheetTrigger>
      <SheetContent side="right" className="flex w-[92vw] max-w-md flex-col bg-background">
        <SheetTitle className="font-heading text-2xl font-normal">Your basket</SheetTitle>
        {items.length ? (
          <>
            <ul className="mt-6 flex-1 divide-y divide-border overflow-y-auto">
              {items.map((i) => <CartLine key={i.id} item={i} onQty={setQty} />)}
            </ul>
            <CartCheckout total={total} />
          </>
        ) : (
          <div className="grid flex-1 place-items-center text-center">
            <div>
              <ShoppingBag className="mx-auto h-8 w-8 text-accent" strokeWidth={1.4} />
              <p className="mt-4 text-sm text-muted-foreground">Your basket is empty.</p>
            </div>
          </div>
        )}
      </SheetContent>
    </Sheet>
  );
}