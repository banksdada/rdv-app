/** @type {import('next').NextConfig} */
// /api/* proxying lives in src/middleware.js so API_URL is read at runtime
// (inside Coolify the API is reachable as http://api:8000, unknown at build).
const nextConfig = {};

export default nextConfig;
