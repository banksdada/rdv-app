"use client";

import { Plus } from "lucide-react";
import { toast } from "sonner";
import { Button } from "@/components/ui/button";
import { Image } from "@/components/ui/image";
import { cn } from "@/lib/utils";
import { fmtGBP } from "@/lib/format";
import { CATEGORY_META } from "@/lib/shop";
import { useCart } from "@/lib/CartContext";

export default function ProductCard({ product }) {
  const { add } = useCart();
  const meta = CATEGORY_META[product.category] ?? CATEGORY_META["Revision guide"];
  const Icon = meta.icon;
  const tags = [product.level, product.subject].filter(Boolean).join(" · ");

  return (
    <article className="flex flex-col overflow-hidden rounded-[20px] border border-border bg-card transition-shadow hover:shadow-lg">
      {product.image_url ? (
        <Image src={product.image_url} alt={product.name} className="aspect-[4/3] w-full" />
      ) : (
        <div className={cn("grid aspect-[4/3] place-items-center", meta.tile)}>
          <Icon className="h-14 w-14" strokeWidth={1.2} />
        </div>
      )}
      <div className="flex flex-1 flex-col p-6">
        {tags && <p className="eyebrow">{tags}</p>}
        <h3 className="mt-2 text-xl leading-snug">{product.name}</h3>
        <p className="mt-2 flex-1 text-sm text-muted-foreground">{product.description}</p>
        <div className="mt-6 flex items-center justify-between">
          <span className="font-heading text-2xl text-primary">{fmtGBP((product.price_pence || 0) / 100)}</span>
          <Button size="sm" className="rounded-full px-4" onClick={() => { add(product); toast.success(`Added to your basket`); }}>
            <Plus /> Add
          </Button>
        </div>
      </div>
    </article>
  );
}