import { defineConfig, devices } from "@playwright/test";

const apiPython = process.platform === "win32"
  ? ".venv\\Scripts\\python.exe"
  : "python";

export default defineConfig({
  testDir: "./e2e",
  fullyParallel: false,
  forbidOnly: !!process.env.CI,
  workers: 1,
  retries: 0,
  reporter: "list",
  outputDir: "test-results",
  use: {
    baseURL: "http://localhost:3000",
    trace: "retain-on-failure",
  },
  projects: [
    { name: "chromium", use: { ...devices["Desktop Chrome"] } },
  ],
  webServer: [
    {
      command: `${apiPython} -m uvicorn agentic_rag.api.server:app --host 127.0.0.1 --port 8000`,
      cwd: "..",
      env: { FAKE_MODE: "true", PYTHONPATH: "src" },
      url: "http://localhost:8000/health",
      reuseExistingServer: false,
    },
    {
      command: "npm run build && npm run start",
      cwd: ".",
      url: "http://localhost:3000",
      reuseExistingServer: false,
    },
  ],
});
