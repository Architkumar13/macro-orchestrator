"use client";

import { Card } from "@/components/ui/card";
import { Button } from "@/components/ui/button";
import { useRouter } from "next/navigation";
import { useApi } from "@/lib/api";
import { useQuery } from "@tanstack/react-query";
import toast from "react-hot-toast";

type TodayResp = {
  summary?: { protein_g?: number; calories?: number };
};
type GoalsResp = { protein_g?: number; calories_max?: number };

export function MacrosHeroCard() {
  const api = useApi();
  const router = useRouter();
  const { data: today } = useQuery<TodayResp>({
    queryKey: ["intake", "today"],
    queryFn: () => api.orch("/api/v1/intake/today") as Promise<TodayResp>,
  });
  const { data: goals } = useQuery<GoalsResp>({
    queryKey: ["goals"],
    queryFn: () => api.orch("/api/v1/goals") as Promise<GoalsResp>,
  });
  const remainingProtein = Math.max(
    0,
    (goals?.protein_g ?? 0) - (today?.summary?.protein_g ?? 0),
  );
  const remainingCalories = Math.max(
    0,
    (goals?.calories_max ?? 0) - (today?.summary?.calories ?? 0),
  );

  async function startDaily() {
    try {
      const resp = (await api.orch("/api/v1/sync/daily", {
        method: "POST",
      })) as { run_id: string };
      router.push(`/sync/${resp.run_id}`);
    } catch (e) {
      toast.error(e instanceof Error ? e.message : "Failed to start sync");
    }
  }

  return (
    <Card className="p-8">
      <p className="text-sm text-muted-foreground">Today</p>
      <h2 className="text-3xl font-bold mt-1">
        {Math.round(remainingProtein)}g protein remaining
      </h2>
      <p className="text-muted-foreground">
        {Math.round(remainingCalories)} cal to play with
      </p>
      <Button className="mt-6" onClick={startDaily}>
        Get tonight&apos;s recommendation
      </Button>
    </Card>
  );
}
