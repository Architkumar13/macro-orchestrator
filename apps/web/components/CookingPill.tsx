"use client";
import { Loader2 } from "lucide-react";

interface Props {
  label: string;
  step: number;
  of: number;
}

/**
 * 3-state cooking pill replacing the old per-node pipeline view.
 * Driven by `cooking_state` SSE events from the orchestrator's `_drive`.
 */
export function CookingPill({ label, step, of }: Props) {
  return (
    <div className="flex flex-col items-center gap-3 py-12">
      <div className="flex items-center gap-3 rounded-full bg-orange-50 px-6 py-3 text-orange-900 shadow-sm">
        <Loader2 className="h-5 w-5 animate-spin" />
        <span className="font-medium">{label}</span>
      </div>
      <div className="flex gap-1">
        {Array.from({ length: of }, (_, i) => (
          <div
            key={i}
            className={`h-1.5 w-10 rounded-full transition-colors ${
              i < step ? "bg-orange-500" : "bg-orange-100"
            }`}
          />
        ))}
      </div>
    </div>
  );
}
