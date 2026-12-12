"use client";

import { cn } from "@/lib/utils";

// Pill-style choices. `multiple` → value is an array; otherwise a single string.
export default function ChipGroup({ label, options, value, onChange, multiple = false }) {
  const isOn = (o) => (multiple ? value.includes(o) : value === o);
  const toggle = (o) => {
    if (!multiple) return onChange(o);
    onChange(value.includes(o) ? value.filter((v) => v !== o) : [...value, o]);
  };
  return (
    <fieldset className="space-y-2.5">
      <legend className="text-sm font-medium">{label}</legend>
      <div className="flex flex-wrap gap-2 pt-1">
        {options.map((o) => (
          <button
            key={o}
            type="button"
            aria-pressed={isOn(o)}
            onClick={() => toggle(o)}
            className={cn(
              "rounded-full border px-4 py-2 text-[13px] transition-colors",
              isOn(o) ? "border-primary bg-primary text-primary-foreground" : "border-border bg-background hover:border-primary/40",
            )}
          >
            {o}
          </button>
        ))}
      </div>
    </fieldset>
  );
}