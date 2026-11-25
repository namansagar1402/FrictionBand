import react from "@vitejs/plugin-react";
import { defineConfig } from "vitest/config";

// base "./" + HashRouter: the built site works from any folder or sub-path.
export default defineConfig({
  base: "./",
  plugins: [react()],
  build: {
    target: "es2022",
    // ECharts (tree-shaken to four chart types) is about 575 kB minified, 195 kB gzipped, in its own chunk.
    chunkSizeWarningLimit: 600,
    rolldownOptions: {
      output: {
        codeSplitting: {
          groups: [{ name: "charts", test: /node_modules[\\/](echarts|zrender)[\\/]/ }],
        },
      },
    },
  },
  test: {
    environment: "node",
    include: ["src/**/*.test.ts"],
  },
});
