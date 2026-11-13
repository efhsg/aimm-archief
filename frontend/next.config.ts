import type { NextConfig } from "next";

// Next.js legt rewrites vast tijdens `next build`; de web-image krijgt AIMM_API_URL
// daarom als build-argument. Wijzigen vraagt een nieuwe build van `web`.
function apiUrl(): string {
  const value = process.env.AIMM_API_URL;
  if (!value) {
    throw new Error("AIMM_API_URL ontbreekt (interne API-URL, bijvoorbeeld http://api:8000)");
  }
  return value.replace(/\/+$/, "");
}

const nextConfig: NextConfig = {
  poweredByHeader: false,
  experimental: {
    proxyTimeout: 660_000,
    // De rewrite buffert een requestbody standaard tot 10 MB. Documenten mogen 50 MB
    // zijn (F2.4); net daarboven, zodat de API zelf een te groot bestand weigert (413).
    proxyClientMaxBodySize: "51mb",
  },
  // Alleen de publieke API doorsturen; health-routes blijven intern.
  rewrites: async () => [{ source: "/api/v1/:path*", destination: `${apiUrl()}/api/v1/:path*` }],
};

export default nextConfig;
