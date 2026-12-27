import type { NextConfig } from "next";

// Development only: in a deployment Caddy sends /api to the backend (deploy/Caddyfile).
// Either way the browser sees one origin, so the session cookie works without CORS.
const backend = process.env.BACKEND_URL ?? "http://127.0.0.1:8000";

const config: NextConfig = {
  output: "standalone",
  async rewrites() {
    if (process.env.NODE_ENV === "production") return [];
    return [{ source: "/api/:path*", destination: `${backend}/api/:path*` }];
  },
};

export default config;
