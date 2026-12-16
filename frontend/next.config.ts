import type { NextConfig } from "next";

const nextConfig: NextConfig = {
  // Servidor autocontenido en .next/standalone: la imagen de Docker solo lleva
  // lo necesario para ejecutar (sin node_modules completos ni el código fuente).
  output: "standalone",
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
