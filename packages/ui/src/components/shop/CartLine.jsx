"use client";

import { Minus, Plus, Trash2 } from "lucide-react";
import { Button } from "@/components/ui/button";
import { fmtGBP } from "@/lib/format";

export default function CartLine({ item, onQty }) {
  return (
    <li className="flex items-start justify-between gap-4 py-4">
      <div className="min-w-0">
        <p className="text-[14.5px] font-medium leading-snug">{item.name}</p>
        <p className="mt-0.5 text-xs text-muted-foreground">{item.category} · {fmtGBP((item.price_pence || 0) / 100)} each</p>
        <div className="mt-3 flex items-center gap-1">
          <Button variant="outline" size="icon" className="h-7 w-7 rounded-full" onClick={() => onQty(item.id, item.qty - 1)} aria-label="Remove one"><Minus /></Button>
          <span className="w-8 text-center text-sm">{item.qty}</span>
          <Button variant="outline" size="icon" className="h-7 w-7 rounded-full" onClick={() => onQty(item.id, item.qty + 1)} aria-label="Add one"><Plus /></Button>
        </div>
      </div>
      <div className="flex flex-col items-end gap-2">
        <span className="font-medium">{fmtGBP(((item.price_pence || 0) * item.qty) / 100)}</span>
        <Button variant="ghost" size="icon" className="h-7 w-7 text-muted-foreground" onClick={() => onQty(item.id, 0)} aria-label="Remove item"><Trash2 /></Button>
      </div>
    </li>
  );
}