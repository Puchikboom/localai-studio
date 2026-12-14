import { defineConfig } from "@playwright/test";

/**
 * E2E configuration.
 *
 * Uses the system Chromium (no browser download) unless PLAYWRIGHT_CHROMIUM is
 * set. Both the backend and the frontend dev server are started automatically;
 * existing servers are reused when already running.
 */
export default defineConfig({
  testDir: "./e2e",
  testIgnore: /demo\.spec\.ts/,
  timeout: 60_000,
  expect: { timeout: 10_000 },
  fullyParallel: false,
  reporter: [["list"]],
  use: {
    baseURL: "http://127.0.0.1:5173",
    launchOptions: {
      executablePath: process.env.PLAYWRIGHT_CHROMIUM || "/usr/bin/chromium",
    },
  },
  webServer: [
    {
      command:
        "cd ../backend && uv run uvicorn app.main:app --host 127.0.0.1 --port 8077",
      url: "http://127.0.0.1:8077/api/health",
      reuseExistingServer: true,
      timeout: 60_000,
    },
    {
      command: "npm run dev",
      url: "http://127.0.0.1:5173",
      reuseExistingServer: true,
      timeout: 60_000,
    },
  ],
});
