import type { NextConfig } from "next";

const nextConfig: NextConfig = {
  experimental: {
    // Auth state lives in the browser, so guarded pages cannot render on the server.
    instantInsights: { validationLevel: "manual-warning" },
  },
  /* config options here */
  cacheComponents: true,
  partialPrefetching: true,
  turbopack: {
    rules: {
      "*.css": {
        loaders: ["@tailwindcss/turbopack"],
        as: "*.css",
      },
    },
  },
};

export default nextConfig;
