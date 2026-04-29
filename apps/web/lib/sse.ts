"use client";

import { useEffect, useState } from "react";
import { SSEEvent } from "./schemas";

export function useSSE(
  url: string | null,
  getToken: () => Promise<string | null>,
) {
  const [events, setEvents] = useState<SSEEvent[]>([]);
  const [done, setDone] = useState(false);

  useEffect(() => {
    if (!url) return;
    let cancelled = false;
    let es: EventSource | null = null;
    (async () => {
      const token = await getToken();
      // EventSource cannot set Authorization headers, so the orchestrator
      // also accepts ?token= for SSE specifically.
      const u = new URL(url);
      if (token) u.searchParams.set("token", token);
      es = new EventSource(u.toString());
      es.onmessage = (e: MessageEvent<string>) => {
        if (cancelled) return;
        try {
          const parsed = SSEEvent.parse(JSON.parse(e.data));
          setEvents((prev) => [...prev, parsed]);
          if (parsed.type === "done" || parsed.type === "error") {
            setDone(true);
            es?.close();
          }
        } catch {
          // ignore unparseable events
        }
      };
      es.onerror = () => {
        if (!cancelled) {
          setDone(true);
          es?.close();
        }
      };
    })();
    return () => {
      cancelled = true;
      es?.close();
    };
    // eslint-disable-next-line react-hooks/exhaustive-deps
  }, [url]);

  return { events, done };
}
