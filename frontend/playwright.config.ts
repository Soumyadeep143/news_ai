import { defineConfig } from "@playwright/test";

/**
 * The suite runs against a real deployment: the live URL by default, or a
 * local preview with BASE_URL=http://localhost:4173. It uses the system Chrome
 * so no browser download is needed in CI.
 */
export default defineConfig({
  testDir: "./tests",
  timeout: 90_000,
  expect: { timeout: 20_000 },
  fullyParallel: false,
  workers: 2,
  reporter: [["list"]],
  use: {
    baseURL: process.env.BASE_URL ?? "https://ai-news-dashboard-soumyadeep143s-projects.vercel.app",
    channel: "chrome",
    screenshot: "only-on-failure",
    trace: "off",
  },
});
