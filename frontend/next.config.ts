import type { NextConfig } from "next";

const backend = process.env.ADVISOR_BACKEND_ORIGIN ?? "http://127.0.0.1:8000";

const config: NextConfig = {
  async rewrites() {
    return [
      {
        source: "/api/v1/auth/:path*",
        destination: `${backend}/api/v1/auth/:path*`,
      },
    ];
  },
};

export default config;
