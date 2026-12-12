"use client";

import { useState } from "react";
import Link from "next/link";
import { Menu } from "lucide-react";
import { Sheet, SheetContent, SheetTrigger, SheetTitle } from "@/components/ui/sheet";
import { Button } from "@/components/ui/button";
import { useAuth } from "@/lib/AuthContext";
import { NAV } from "@/components/site/SiteHeader";

export default function MobileNav() {
  const [open, setOpen] = useState(false);
  const { isAuthenticated, navigateToLogin } = useAuth();

  return (
    <Sheet open={open} onOpenChange={setOpen}>
      <SheetTrigger asChild>
        <Button variant="ghost" size="icon" className="lg:hidden" aria-label="Open menu">
          <Menu className="h-5 w-5" />
        </Button>
      </SheetTrigger>
      <SheetContent side="right" className="w-[86vw] max-w-sm bg-background">
        <SheetTitle className="font-heading text-2xl font-normal">Menu</SheetTitle>
        <nav className="mt-10 flex flex-col gap-1">
          {NAV.map((n) => (
            <Link key={n.hash} href="/" hash={n.hash} onClick={() => setOpen(false)} className="border-b border-border/70 py-4 font-heading text-2xl">
              {n.label}
            </Link>
          ))}
          <Link href="/shop" onClick={() => setOpen(false)} className="border-b border-border/70 py-4 font-heading text-2xl">Shop</Link>
          {isAuthenticated ? (
            <Link href="/login" onClick={() => setOpen(false)} className="py-4 font-heading text-2xl text-brass">My portal</Link>
          ) : (
            <button onClick={navigateToLogin} className="py-4 text-left font-heading text-2xl text-brass">Sign in</button>
          )}
        </nav>
      </SheetContent>
    </Sheet>
  );
}