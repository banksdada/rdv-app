import { Toaster } from "sonner";
import SiteHeader from "@/components/site/SiteHeader";
import SiteFooter from "@/components/site/SiteFooter";
import { CartProvider } from "@/lib/CartContext";
import "./globals.css";

export const metadata = {
  title: "RDV Tutors | Online English, Maths & Science Tuition",
  description:
    "PhD-qualified GCSE examiners delivering affordable online English, Maths and Science tuition from KS2 to A-Level.",
};

async function maintenanceMode() {
  const apiUrl = process.env.API_URL || process.env.NEXT_PUBLIC_API_URL || "http://localhost:8000";
  try {
    const res = await fetch(`${apiUrl}/api/maintenance`, { cache: "no-store" });
    if (!res.ok) return "off";
    return (await res.json()).mode || "off";
  } catch {
    return "off"; // fail open: a sick API status endpoint must not blank the site
  }
}

export default async function RootLayout({ children }) {
  const mode = await maintenanceMode();
  if (mode === "closed") {
    return (
      <html lang="en-GB">
        <head>
          <link rel="preconnect" href="https://fonts.googleapis.com" />
          <link rel="preconnect" href="https://fonts.gstatic.com" crossOrigin="anonymous" />
          <link
            href="https://fonts.googleapis.com/css2?family=Hedvig+Letters+Serif:opsz@12..24&family=Inter:wght@400;500;600&display=swap"
            rel="stylesheet"
          />
        </head>
        <body>
          <div className="mx-auto max-w-xl px-5 py-24 text-center md:py-32">
            <p className="eyebrow">RDV Tutors</p>
            <h1 className="mt-3 text-4xl leading-tight">We&apos;ll be right back</h1>
            <p className="mt-4 text-[15px] text-muted-foreground">
              We&apos;re doing a little maintenance. Everything will be back shortly — thank you for your patience.
            </p>
          </div>
          <Toaster />
        </body>
      </html>
    );
  }
  return (
    <html lang="en-GB">
      <head>
        <link rel="preconnect" href="https://fonts.googleapis.com" />
        <link rel="preconnect" href="https://fonts.gstatic.com" crossOrigin="anonymous" />
        <link
          href="https://fonts.googleapis.com/css2?family=Hedvig+Letters+Serif:opsz@12..24&family=Inter:wght@400;500;600&display=swap"
          rel="stylesheet"
        />
      </head>
      <body>
        <CartProvider>
          <div className="min-h-screen">
            <SiteHeader />
            <main>{children}</main>
            <SiteFooter />
          </div>
        </CartProvider>
        <Toaster />
      </body>
    </html>
  );
}
