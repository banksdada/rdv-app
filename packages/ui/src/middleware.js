// Runtime proxy: /api/* and the admin path are forwarded to the API service.
// Env is read at runtime (not baked at build), so Coolify can set
// API_URL=http://api:8000 and ADMIN_PATH=<secret> per deployment.
import { NextResponse } from "next/server";

export function middleware(request) {
  const { pathname, search } = request.nextUrl;
  const adminPath = (process.env.ADMIN_PATH || "/admin").replace(/\/$/, "");
  const apiUrl = (process.env.API_URL || "http://localhost:8000").replace(/\/$/, "");
  if (pathname === "/admin/error-log") return NextResponse.next(); // UI page, not API
  if (pathname.startsWith("/api/") || pathname === adminPath || pathname.startsWith(`${adminPath}/`)) {
    return NextResponse.rewrite(`${apiUrl}${pathname}${search}`);
  }
  return NextResponse.next();
}

export const config = {
  // Broad matcher: the admin path is env-configured, so it cannot be listed
  // statically here. Non-matching paths fall through immediately.
  matcher: ["/((?!_next/static|_next/image|favicon.ico|media/|fonts/).*)"],
};
