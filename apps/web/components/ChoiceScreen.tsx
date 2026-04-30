"use client";
import { ChefHat, Utensils } from "lucide-react";
import Link from "next/link";

interface Props {
  runId: string;
  dishName: string;
}

/**
 * Two-button screen shown after the cook_or_order graph finishes (`ready`):
 * dispatch the user to either the restaurants panel or the recipes panel.
 */
export function ChoiceScreen({ runId, dishName }: Props) {
  return (
    <div className="flex flex-col items-center gap-6 py-12">
      <h2 className="text-2xl font-semibold text-center">
        Ready! Found options for{" "}
        <span className="text-orange-600">{dishName}</span>
      </h2>
      <div className="grid gap-4 sm:grid-cols-2">
        <Link
          href={`/sync/${runId}/order`}
          className="group flex flex-col items-center gap-3 rounded-2xl border-2 border-orange-200 bg-orange-50 p-8 transition-colors hover:bg-orange-100 sm:w-72"
        >
          <Utensils className="h-12 w-12 text-orange-500" />
          <span className="text-xl font-semibold">Let&apos;s Order</span>
          <span className="text-sm text-orange-700">
            Restaurants serving this dish
          </span>
        </Link>
        <Link
          href={`/sync/${runId}/cook`}
          className="group flex flex-col items-center gap-3 rounded-2xl border-2 border-emerald-200 bg-emerald-50 p-8 transition-colors hover:bg-emerald-100 sm:w-72"
        >
          <ChefHat className="h-12 w-12 text-emerald-500" />
          <span className="text-xl font-semibold">Let&apos;s Cook</span>
          <span className="text-sm text-emerald-700">
            Recipes to make it at home
          </span>
        </Link>
      </div>
    </div>
  );
}
