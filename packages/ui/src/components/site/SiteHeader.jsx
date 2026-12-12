"use client";

import Link from "next/link";
import { Button } from "@/components/ui/button";
import { useAuth } from "@/lib/AuthContext";
import Wordmark from "@/components/site/Wordmark";
import MobileNav from "@/components/site/MobileNav";
import CartSheet from "@/components/shop/CartSheet";

export const NAV = [
  { label: "About", hash: "about" },
  { label: "Tuition", hash: "services" },
  { label: "Subjects", hash: "subjects" },
  { label: "Reviews", hash: "reviews" },
  { label: "Smart Learning Hub", hash: "portal" },
];

export default function SiteHeader() {
  const { isAuthenticated, isLoadingAuth, navigateToLogin } = useAuth();

  return (
    <header className="sticky top-0 z-40 border-b border-border/60 bg-background/80 backdrop-blur-xl">
      <div className="mx-auto flex h-[72px] max-w-7xl items-center justify-between px-5 md:px-8">
        <Wordmark />
        <nav className="hidden items-center gap-8 lg:flex">
          {NAV.map((n) => (
            <Link key={n.hash} href="/" hash={n.hash} className="text-[13.5px] text-foreground/70 transition-colors hover:text-foreground">
              {n.label}
            </Link>
          ))}
          <Link href="/shop" className="text-[13.5px] text-foreground/70 transition-colors hover:text-foreground">
            Shop
          </Link>
        </nav>
        <div className="flex items-center gap-2">
          {!isLoadingAuth && (
            isAuthenticated ? (
              <Button asChild variant="ghost" className="hidden rounded-full sm:inline-flex">
                <Link href="/login">My portal</Link>
              </Button>
            ) : (
              <Button variant="ghost" className="hidden rounded-full sm:inline-flex" onClick={navigateToLogin}>
                Sign in
              </Button>
            )
          )}
          <CartSheet />
          <Button asChild className="rounded-full px-5">
            <Link href="/#enquire">Enquire</Link>
          </Button>
          <MobileNav />
        </div>
      </div>
    </header>
  );
}