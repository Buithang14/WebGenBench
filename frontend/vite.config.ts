import { defineConfig } from "vite";
import react from "@vitejs/plugin-react";

export default defineConfig({
  plugins: [react()],
  server: {
    port: 5173,
    proxy: {
      "/api": {
        target: "http://127.0.0.1:8000",
        changeOrigin: true,
      },
      "/assets": {
        target: "http://127.0.0.1:8000",
        changeOrigin: true,
      },
      "/ws": {
        target: "ws://127.0.0.1:8000",
        ws: true,
      },
    },
  },
  build: {
    outDir: "dist",
    assetsDir: "spa-assets",
    chunkSizeWarningLimit: 5000,
    rollupOptions: {
      output: {
        manualChunks: {
          "react-vendor": ["react", "react-dom", "react-router-dom", "@tanstack/react-query"],
          "plotly-vendor": ["plotly.js-dist-min", "react-plotly.js"],
          "codemirror-vendor": [
            "@uiw/react-codemirror",
            "@codemirror/lang-html",
            "@codemirror/lang-css",
            "@codemirror/lang-javascript",
            "@codemirror/lang-json",
            "@codemirror/theme-one-dark",
          ],
        },
      },
    },
  },
});
