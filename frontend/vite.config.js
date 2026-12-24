import { djangoFallback } from "./build/fallback.js";
import { fileURLToPath } from "node:url";
import tailwindcss from "@tailwindcss/vite";
import { defineConfig } from "vite";

export default defineConfig({
  plugins: [tailwindcss(), djangoFallback()],
  resolve: { alias: { "@": fileURLToPath(new URL("./src", import.meta.url)) } },
  build: {
    outDir: "../backend/apps/static/dashboard",
    emptyOutDir: true,
    lib: {
      entry: "src/main.jsx",
      formats: ["es"],
      fileName: () => "main.js",
      cssFileName: "style",
    },
  },
  define: { "process.env.NODE_ENV": JSON.stringify("production") },
});
