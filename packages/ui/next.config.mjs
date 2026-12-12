const API_URL = process.env.API_URL || process.env.NEXT_PUBLIC_API_URL || "http://localhost:8000";

/** @type {import('next').NextConfig} */
const nextConfig = {
  // Browser calls /api/* same-origin; Next proxies to the API container.
  // Single public origin on Coolify, no CORS, no exposed API port needed.
  async rewrites() {
    const adminPath = (process.env.NEXT_PUBLIC_ADMIN_PATH || "/admin").replace(/\/$/, "");
    return [
      { source: "/api/:path*", destination: `${API_URL}/api/:path*` },
      // Admin UI (error log) reaches the API same-origin without exposing its port.
      { source: `${adminPath}/:path*`, destination: `${API_URL}${adminPath}/:path*` },
    ];
  },
};

export default nextConfig;
