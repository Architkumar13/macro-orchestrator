"use client";

import { Card } from "@/components/ui/card";
import { useApi } from "@/lib/api";
import { useQuery } from "@tanstack/react-query";

type Order = {
  _id: string;
  status: string;
  executed_at: string;
  mcp_response?: { order_id?: string };
};
type OrdersResp = { orders?: Order[] };

export default function OrdersPage() {
  const api = useApi();
  const { data } = useQuery<OrdersResp>({
    queryKey: ["orders"],
    queryFn: () => api.orch("/api/v1/orders") as Promise<OrdersResp>,
  });

  return (
    <div className="container mx-auto py-10 max-w-3xl space-y-3">
      <h1 className="text-2xl font-bold">Orders</h1>
      {data?.orders?.map((o) => (
        <Card key={o._id} className="p-4">
          <p className="font-semibold">{o.mcp_response?.order_id}</p>
          <p className="text-sm text-muted-foreground">
            {new Date(o.executed_at).toLocaleString()} · {o.status}
          </p>
        </Card>
      ))}
      {(!data || data.orders?.length === 0) && (
        <p className="text-muted-foreground">No orders yet.</p>
      )}
    </div>
  );
}
