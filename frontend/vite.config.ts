import tailwindcss from "@tailwindcss/vite";
import react from "@vitejs/plugin-react";
import { loadEnv } from "vite";
import { defineConfig } from "vitest/config";

const env = loadEnv("", ".", "API_");

export default defineConfig({
  plugins: [react(), tailwindcss()],
  server: {
    host: true,
    proxy: { "/api": env.API_PROXY_TARGET ?? "http://localhost:8000" },
  },
  test: { environment: "jsdom", globals: true },
});
