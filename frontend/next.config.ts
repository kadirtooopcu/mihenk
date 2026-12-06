import type { NextConfig } from "next";

// Panel, API çağrılarını kendi kökeninden yapar; Next bunları Mihenk API'sine aktarır.
// Böylece oturum çerezi birinci taraf kalır ve CORS açmak gerekmez.
// Not: rewrites derleme anında üretilir; MIHENK_API_URL'i `next build` sırasında verin.
const API_URL = (process.env.MIHENK_API_URL ?? "http://127.0.0.1:8000").replace(/\/$/, "");

const securityHeaders = [
  { key: "X-Content-Type-Options", value: "nosniff" },
  { key: "X-Frame-Options", value: "DENY" },
  { key: "Referrer-Policy", value: "same-origin" },
];

const nextConfig: NextConfig = {
  poweredByHeader: false,
  output: "standalone", // Docker imajı için küçük, bağımsız sunucu
  async rewrites() {
    return [{ source: "/api/v1/:path*", destination: `${API_URL}/api/v1/:path*` }];
  },
  async headers() {
    return [{ source: "/:path*", headers: securityHeaders }];
  },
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
