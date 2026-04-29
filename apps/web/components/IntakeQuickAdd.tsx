"use client";

import { useState } from "react";
import { Card } from "@/components/ui/card";
import { Button } from "@/components/ui/button";
import { Input } from "@/components/ui/input";
import { useApi } from "@/lib/api";
import { useQuery, useQueryClient } from "@tanstack/react-query";
import toast from "react-hot-toast";

const CURATED: { name: string; qty_text: string }[] = [
  { name: "2 Boiled Eggs", qty_text: "2 eggs" },
  { name: "Paneer Bhurji", qty_text: "1 bowl (200g paneer)" },
  { name: "Chicken Tikka", qty_text: "150g chicken tikka" },
  { name: "Dal Tadka", qty_text: "1 katori dal" },
  { name: "Roti", qty_text: "1 whole wheat roti" },
  { name: "Whey Protein", qty_text: "1 scoop whey" },
];

type Entry = {
  name: string;
  qty_text: string;
  protein_g: number;
};

type TodayResp = { entries?: Entry[] };

export function IntakeQuickAdd() {
  const api = useApi();
  const qc = useQueryClient();
  const [text, setText] = useState("");
  const { data: today } = useQuery<TodayResp>({
    queryKey: ["intake", "today"],
    queryFn: () => api.orch("/api/v1/intake/today") as Promise<TodayResp>,
  });

  async function log(
    name: string,
    qty_text: string,
    source: "free_text" | "curated",
  ) {
    try {
      await api.orch("/api/v1/intake", {
        method: "POST",
        body: JSON.stringify({ name, qty_text, source }),
      });
      toast.success("Logged");
      qc.invalidateQueries({ queryKey: ["intake", "today"] });
    } catch (e) {
      toast.error(e instanceof Error ? e.message : "Failed to log intake");
    }
  }

  return (
    <Card className="p-6">
      <h3 className="font-semibold">Today&apos;s intake</h3>
      <ul className="mt-2 space-y-1 text-sm">
        {today?.entries?.map((e, i) => (
          <li key={i}>
            {e.name} ({e.qty_text}) —{" "}
            <span className="text-muted-foreground">
              {Math.round(e.protein_g)}g protein
            </span>
          </li>
        ))}
      </ul>
      <div className="mt-4 flex gap-2">
        <Input
          placeholder="e.g. 1 plate chicken biryani"
          value={text}
          onChange={(e) => setText(e.target.value)}
        />
        <Button
          disabled={!text}
          onClick={() => {
            log(text, text, "free_text");
            setText("");
          }}
        >
          Log
        </Button>
      </div>
      <div className="mt-3 flex flex-wrap gap-2">
        {CURATED.map((m) => (
          <Button
            key={m.name}
            variant="outline"
            size="sm"
            onClick={() => log(m.name, m.qty_text, "curated")}
          >
            + {m.name}
          </Button>
        ))}
      </div>
    </Card>
  );
}
