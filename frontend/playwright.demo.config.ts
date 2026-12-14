import { defineConfig } from "@playwright/test";

/**
 * Configuration used only to record the product demo video.
 * Reuses the running dev servers; writes a webm into docs/demo/.
 */
export default defineConfig({
  testDir: "./e2e",
  testMatch: /demo\.spec\.ts/,
  timeout: 180_000,
  outputDir: "../docs/demo",
  reporter: [["list"]],
  use: {
    baseURL: "http://127.0.0.1:5173",
    viewport: { width: 1280, height: 800 },
    video: { mode: "on", size: { width: 1280, height: 800 } },
    launchOptions: {
      executablePath: process.env.PLAYWRIGHT_CHROMIUM || "/usr/bin/chromium",
    },
  },
});
