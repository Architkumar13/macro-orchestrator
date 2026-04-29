"use client";

import { useState } from "react";
import { Card } from "@/components/ui/card";
import { Button } from "@/components/ui/button";
import { Input } from "@/components/ui/input";
import { Label } from "@/components/ui/label";
import { useApi } from "@/lib/api";
import { useQuery } from "@tanstack/react-query";
import toast from "react-hot-toast";

type GoalsResp = { protein_g?: number; calories_max?: number };

export default function GoalsPage() {
  const api = useApi();
  const { data, isLoading } = useQuery<GoalsResp>({
    queryKey: ["goals"],
    queryFn: () => api.orch("/api/v1/goals") as Promise<GoalsResp>,
  });

  if (isLoading) return null;

  // Re-mount the form on every data change so initial values come from the
  // server. Avoids the useEffect → setState cascade that lint flags.
  return (
    <GoalsForm
      key={`${data?.protein_g ?? ""}:${data?.calories_max ?? ""}`}
      initialProtein={data?.protein_g ?? 160}
      initialCalories={data?.calories_max ?? 2000}
    />
  );
}

function GoalsForm({
  initialProtein,
  initialCalories,
}: {
  initialProtein: number;
  initialCalories: number;
}) {
  const api = useApi();
  const [protein, setProtein] = useState(initialProtein);
  const [calories, setCalories] = useState(initialCalories);

  async function save() {
    try {
      await api.orch("/api/v1/goals", {
        method: "PUT",
        body: JSON.stringify({ protein_g: protein, calories_max: calories }),
      });
      toast.success("Saved");
    } catch (e) {
      toast.error(e instanceof Error ? e.message : "Save failed");
    }
  }

  return (
    <div className="container mx-auto py-10 max-w-md">
      <Card className="p-6 space-y-4">
        <h1 className="text-2xl font-bold">Daily goals</h1>
        <div>
          <Label>Protein (g)</Label>
          <Input
            type="number"
            value={protein}
            onChange={(e) => setProtein(+e.target.value)}
          />
        </div>
        <div>
          <Label>Calories cap</Label>
          <Input
            type="number"
            value={calories}
            onChange={(e) => setCalories(+e.target.value)}
          />
        </div>
        <Button onClick={save}>Save</Button>
      </Card>
    </div>
  );
}
