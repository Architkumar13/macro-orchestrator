import type { NextConfig } from "next";

const nextConfig: NextConfig = {
  images: {
    remotePatterns: [
      // Mock SKU thumbnails use placehold.co; real Instamart CDN would
      // be added here when the swiggy MCP adapter is wired up.
      { protocol: "https", hostname: "placehold.co" },
    ],
  },
};

export default nextConfig;
