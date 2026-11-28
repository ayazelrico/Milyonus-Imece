import { defineConfig } from "@playwright/test";

const secret = "e2e-secret-key-32bytes-minimum!!!";

export default defineConfig({
  testDir: "./e2e",
  timeout: 60_000,
  use: { baseURL: "http://127.0.0.1:5173" },
  webServer: [
    {
      command: "uv run milyonus web start --host 127.0.0.1 --port 8787",
      cwd: "..",
      env: {
        ...process.env,
        MILYONUS_WEB_DEV_AUTH: "1",
        MILYONUS_WEB_SECRET: secret,
        MILYONUS_WEB_SECURE: "0",
        MILYONUS_WEB_DATA: "/tmp/milyonus-playwright-web",
      },
      url: "http://127.0.0.1:8787/healthz",
      reuseExistingServer: false,
      timeout: 120_000,
    },
    {
      command: "npm run dev -- --host 127.0.0.1 --port 5173",
      url: "http://127.0.0.1:5173",
      reuseExistingServer: false,
      timeout: 120_000,
    },
  ],
});
