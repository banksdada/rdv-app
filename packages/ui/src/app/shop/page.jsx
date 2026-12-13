import { getProducts } from "@/lib/api";
import { CATEGORIES } from "@/lib/shop";
import ProductCard from "@/components/shop/ProductCard";

export const metadata = {
  title: "Shop | RDV Tutors",
  description:
    "Revision guides, workbooks, mock exam packs and lesson bundles written by RDV Tutors' GCSE examiners.",
};

// Load products on each request: the API is not running while the image builds.
export const dynamic = "force-dynamic";

export default async function ShopPage() {
  const products = await getProducts();
  const groups = CATEGORIES.map((c) => [c, products.filter((p) => p.category === c)]).filter(
    ([, list]) => list.length
  );

  return (
    <div className="mx-auto max-w-7xl px-5 py-16 md:px-8 md:py-24">
      <p className="eyebrow">RDV Tutors shop</p>
      <h1 className="mt-3 max-w-3xl text-4xl leading-tight md:text-6xl">
        Revision resources written by GCSE examiners
      </h1>
      <p className="mt-4 max-w-2xl text-[15px] text-muted-foreground">
        Guides, workbooks, mock exams and lesson bundles to keep learning going between sessions.
      </p>
      {groups.length ? (
        groups.map(([category, list]) => (
          <section key={category} className="mt-16">
            <h2 className="border-b border-border pb-4 text-2xl md:text-3xl">{category}s</h2>
            <div className="mt-8 grid gap-6 sm:grid-cols-2 lg:grid-cols-3">
              {list.map((p) => (
                <ProductCard key={p.id} product={p} />
              ))}
            </div>
          </section>
        ))
      ) : (
        <p className="mt-16 text-muted-foreground">New resources are coming soon.</p>
      )}
    </div>
  );
}
