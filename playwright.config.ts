import { defineConfig } from "@playwright/test";
export default defineConfig({
  testDir: "./e2e",
  use: { baseURL: "http://127.0.0.1:3100" },
  webServer: [
    {
      command: ".venv/bin/python -m uvicorn backend.app:app --port 8000",
      url: "http://127.0.0.1:8000/openapi.json",
    },
    {
      command: "npm run dev -- --port 3100",
      url: "http://127.0.0.1:3100",
      timeout: 90000,
    },
  ],
});
