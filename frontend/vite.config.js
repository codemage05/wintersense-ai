import { defineConfig } from "vite";
export default defineConfig(({ mode }) => ({
  server: {
    proxy: {
      "^/(locations|recommendations|health)(?:[?]|$)":
        mode === "sam" ? "http://127.0.0.1:3000" : "http://127.0.0.1:8787",
    },
  },
}));
