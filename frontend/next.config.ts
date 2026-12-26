import type { NextConfig } from "next";

const config: NextConfig = {
  output: "export",
  trailingSlash: true,
  // `next dev` talks to a Coordinator on port 8080. The exported site is served by the Coordinator itself.
  ...(process.env.NODE_ENV === "development" && {
    output: undefined,
    skipTrailingSlashRedirect: true,
    rewrites: async () => [{ source: "/api/:path*", destination: "http://127.0.0.1:8080/api/:path*" }],
  }),
};
export default config;
