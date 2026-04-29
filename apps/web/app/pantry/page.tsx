"use client";

import { useState } from "react";
import { Card } from "@/components/ui/card";
import { Button } from "@/components/ui/button";
import { Input } from "@/components/ui/input";
import {
  Table,
  TableBody,
  TableCell,
  TableHead,
  TableHeader,
  TableRow,
} from "@/components/ui/table";
import { useApi } from "@/lib/api";
import { useQuery, useQueryClient } from "@tanstack/react-query";
import toast from "react-hot-toast";

type Item = {
  id: string;
  name: string;
  current_qty: number;
  unit: string;
  threshold_qty: number;
};

type ListResp = { items?: Item[] };

export default function PantryPage() {
  const api = useApi();
  const qc = useQueryClient();
  const [name, setName] = useState("");
  const [qty, setQty] = useState(0);
  const [unit, setUnit] = useState("g");
  const [thr, setThr] = useState(0);

  const { data } = useQuery<ListResp>({
    queryKey: ["pantry"],
    queryFn: () => api.inv("/api/v1/pantry/") as Promise<ListResp>,
  });

  async function add() {
    try {
      await api.inv("/api/v1/pantry/", {
        method: "POST",
        body: JSON.stringify({
          name,
          current_qty: qty,
          unit,
          threshold_qty: thr,
        }),
      });
      qc.invalidateQueries({ queryKey: ["pantry"] });
      setName("");
      setQty(0);
      setThr(0);
    } catch (e) {
      toast.error(e instanceof Error ? e.message : "Add failed");
    }
  }

  async function consume(id: string, defaultQty: number) {
    const v = prompt("Qty consumed:", String(defaultQty * 0.25));
    if (!v) return;
    try {
      await api.inv(`/api/v1/pantry/${id}/consume`, {
        method: "POST",
        body: JSON.stringify({ qty_consumed: +v }),
      });
      qc.invalidateQueries({ queryKey: ["pantry"] });
    } catch (e) {
      toast.error(e instanceof Error ? e.message : "Consume failed");
    }
  }

  return (
    <div className="container mx-auto py-10 max-w-3xl space-y-6">
      <h1 className="text-2xl font-bold">Pantry</h1>
      <Card className="p-6">
        <Table>
          <TableHeader>
            <TableRow>
              <TableHead>Name</TableHead>
              <TableHead>Stock</TableHead>
              <TableHead>Threshold</TableHead>
              <TableHead></TableHead>
            </TableRow>
          </TableHeader>
          <TableBody>
            {data?.items?.map((p) => (
              <TableRow
                key={p.id}
                className={
                  p.current_qty < p.threshold_qty ? "bg-yellow-50" : ""
                }
              >
                <TableCell>{p.name}</TableCell>
                <TableCell>
                  {p.current_qty} {p.unit}
                </TableCell>
                <TableCell>
                  {p.threshold_qty} {p.unit}
                </TableCell>
                <TableCell>
                  <Button
                    size="sm"
                    variant="outline"
                    onClick={() => consume(p.id, p.current_qty)}
                  >
                    Consume
                  </Button>
                </TableCell>
              </TableRow>
            ))}
          </TableBody>
        </Table>
      </Card>
      <Card className="p-6 space-y-3">
        <h2 className="font-semibold">Add item</h2>
        <div className="grid grid-cols-4 gap-2">
          <Input
            placeholder="Name"
            value={name}
            onChange={(e) => setName(e.target.value)}
          />
          <Input
            type="number"
            placeholder="Qty"
            value={qty}
            onChange={(e) => setQty(+e.target.value)}
          />
          <Input
            placeholder="Unit (g/ml/pc)"
            value={unit}
            onChange={(e) => setUnit(e.target.value)}
          />
          <Input
            type="number"
            placeholder="Threshold"
            value={thr}
            onChange={(e) => setThr(+e.target.value)}
          />
        </div>
        <Button onClick={add} disabled={!name || qty <= 0}>
          Add
        </Button>
      </Card>
    </div>
  );
}
