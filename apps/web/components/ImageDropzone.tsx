"use client";

import { useDropzone } from "react-dropzone";
import { Card } from "@/components/ui/card";
import { useRouter } from "next/navigation";
import { useApi } from "@/lib/api";
import toast from "react-hot-toast";

export function ImageDropzone() {
  const router = useRouter();
  const api = useApi();
  const { getRootProps, getInputProps, isDragActive } = useDropzone({
    accept: {
      "image/jpeg": [".jpg", ".jpeg"],
      "image/png": [".png"],
      "image/webp": [".webp"],
    },
    maxSize: 5 * 1024 * 1024,
    multiple: false,
    onDrop: async (files) => {
      if (files.length === 0) return;
      const fd = new FormData();
      fd.append("image", files[0]);
      try {
        // cook_or_order graph: identifies the dish, finds restaurants serving
        // it, generates recipe variations, cross-references the pantry — all
        // in one run. Replaces the legacy /api/v1/sync/image endpoint.
        const resp = (await api.orch("/api/v1/image-flow", {
          method: "POST",
          body: fd,
        })) as { run_id: string };
        router.push(`/sync/${resp.run_id}`);
      } catch (e) {
        toast.error(e instanceof Error ? e.message : "Upload failed");
      }
    },
  });

  return (
    <Card
      {...getRootProps()}
      className="p-12 border-dashed border-2 cursor-pointer hover:bg-accent transition-colors text-center"
    >
      <input {...getInputProps()} />
      <p className="font-semibold">
        {isDragActive ? "Drop the photo..." : "Cook or Order"}
      </p>
      <p className="text-sm text-muted-foreground mt-2">
        Drop a JPEG/PNG/WebP under 5MB. We&apos;ll find restaurants serving the
        dish and show recipes to make it at home.
      </p>
    </Card>
  );
}
