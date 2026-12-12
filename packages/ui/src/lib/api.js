// Server-side API access. API_URL is set per-environment
// (Coolify compose: http://api:8000, local dev: http://localhost:8000).
const API_URL = process.env.API_URL || process.env.NEXT_PUBLIC_API_URL || "http://localhost:8000";

export async function getProducts() {
  const res = await fetch(`${API_URL}/api/products`, { next: { revalidate: 60 } });
  if (!res.ok) throw new Error(`products fetch failed: ${res.status}`);
  return res.json();
}
