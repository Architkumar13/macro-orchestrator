"use client";

import { useState } from "react";
import { useRouter } from "next/navigation";
import toast from "react-hot-toast";
import { Button } from "@/components/ui/button";
import { Card } from "@/components/ui/card";
import { Input } from "@/components/ui/input";
import { Label } from "@/components/ui/label";
import { useApi } from "@/lib/api";

type PantrySeed = { name: string; qty: number; unit: string; threshold: number };

export default function OnboardingPage() {
  const router = useRouter();
  const api = useApi();
  const [step, setStep] = useState<1 | 2>(1);
  const [protein, setProtein] = useState(160);
  const [calories, setCalories] = useState(2000);
  const [pantry, setPantry] = useState<PantrySeed[]>([
    { name: "Paneer", qty: 200, unit: "g", threshold: 100 },
    { name: "Eggs", qty: 12, unit: "pc", threshold: 6 },
  ]);
  const [busy, setBusy] = useState(false);

  async function finish() {
    setBusy(true);
    try {
      await api.orch("/api/v1/goals", {
        method: "PUT",
        body: JSON.stringify({ protein_g: protein, calories_max: calories }),
      });
      for (const p of pantry) {
        if (!p.name || p.qty <= 0) continue;
        await api.inv("/api/v1/pantry/", {
          method: "POST",
          body: JSON.stringify({
            name: p.name,
            current_qty: p.qty,
            unit: p.unit,
            threshold_qty: p.threshold,
          }),
        });
      }
      toast.success("Onboarding complete");
      router.push("/dashboard");
    } catch (e) {
      toast.error(e instanceof Error ? e.message : "Onboarding failed");
    } finally {
      setBusy(false);
    }
  }

  return (
    <div className="container mx-auto max-w-xl py-12">
      <Card className="p-8 space-y-6">
        <h1 className="text-2xl font-bold">Welcome</h1>
        {step === 1 && (
          <div className="space-y-4">
            <h2 className="text-lg font-semibold">Set your daily targets</h2>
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
            <Button onClick={() => setStep(2)}>Next: Pantry</Button>
          </div>
        )}
        {step === 2 && (
          <div className="space-y-4">
            <h2 className="text-lg font-semibold">Seed your pantry</h2>
            {pantry.map((p, i) => (
              <div key={i} className="grid grid-cols-4 gap-2">
                <Input
                  placeholder="Name"
                  value={p.name}
                  onChange={(e) =>
                    setPantry((arr) =>
                      arr.map((x, j) =>
                        j === i ? { ...x, name: e.target.value } : x,
                      ),
                    )
                  }
                />
                <Input
                  type="number"
                  placeholder="Qty"
                  value={p.qty}
                  onChange={(e) =>
                    setPantry((arr) =>
                      arr.map((x, j) =>
                        j === i ? { ...x, qty: +e.target.value } : x,
                      ),
                    )
                  }
                />
                <Input
                  placeholder="Unit"
                  value={p.unit}
                  onChange={(e) =>
                    setPantry((arr) =>
                      arr.map((x, j) =>
                        j === i ? { ...x, unit: e.target.value } : x,
                      ),
                    )
                  }
                />
                <Input
                  type="number"
                  placeholder="Threshold"
                  value={p.threshold}
                  onChange={(e) =>
                    setPantry((arr) =>
                      arr.map((x, j) =>
                        j === i ? { ...x, threshold: +e.target.value } : x,
                      ),
                    )
                  }
                />
              </div>
            ))}
            <Button
              variant="outline"
              onClick={() =>
                setPantry((arr) => [
                  ...arr,
                  { name: "", qty: 0, unit: "g", threshold: 0 },
                ])
              }
            >
              + Add another
            </Button>
            <div className="flex gap-2">
              <Button variant="ghost" onClick={() => setStep(1)} disabled={busy}>
                Back
              </Button>
              <Button onClick={finish} disabled={busy}>
                {busy ? "Saving..." : "Finish"}
              </Button>
            </div>
          </div>
        )}
      </Card>
    </div>
  );
}
