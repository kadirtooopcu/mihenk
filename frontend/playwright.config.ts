import { defineConfig, devices } from "@playwright/test";
import path from "node:path";

// Uçtan uca test: gerçek API + örnek ajan + derlenmiş panel, hepsi ayrı portlarda.
// Kullanıcının açık demo sunucularıyla (8000/8001/3000) çakışmaz.
const API_PORT = 8100;
const AGENT_PORT = 8101;
const PANEL_PORT = 3100;

const isWin = process.platform === "win32";
const python =
  process.env.MIHENK_PYTHON ??
  path.resolve(__dirname, "..", ".venv", isWin ? "Scripts/python.exe" : "bin/python");
const dbFile = path.resolve(__dirname, "test-results", `e2e-${Date.now()}.db`).replaceAll("\\", "/");

export const E2E_ADMIN = { email: "e2e@mihenk.test", password: "e2e-yalnizca-test-parolasi" };

export default defineConfig({
  testDir: "./e2e",
  timeout: 60_000,
  fullyParallel: false,
  workers: 1,
  reporter: [["list"]],
  use: {
    baseURL: `http://127.0.0.1:${PANEL_PORT}`,
    trace: "off",
    // MIHENK_RECORD_VIDEO=1 ile her testin videosu test-results/ altına kaydedilir (demo için).
    video: process.env.MIHENK_RECORD_VIDEO ? { mode: "on", size: { width: 1280, height: 720 } } : "off",
    locale: "tr-TR",
  },
  projects: [{ name: "chromium", use: { ...devices["Desktop Chrome"] } }],
  webServer: [
    {
      command: `"${python}" -m uvicorn naive_agent:app --app-dir ../agents/naive_agent --host 127.0.0.1 --port ${AGENT_PORT}`,
      url: `http://127.0.0.1:${AGENT_PORT}/health`,
      reuseExistingServer: false,
    },
    {
      command: `"${python}" -m uvicorn --factory mihenk.main:app_factory --app-dir ../backend/src --host 127.0.0.1 --port ${API_PORT}`,
      url: `http://127.0.0.1:${API_PORT}/health`,
      reuseExistingServer: false,
      env: {
        MIHENK_ENV: "test",
        MIHENK_SECRET_KEY: "e2e-yalnizca-test-icin-gizli-anahtar-0123456789",
        MIHENK_DATABASE_URL: `sqlite:///${dbFile}`,
        MIHENK_ADMIN_EMAIL: E2E_ADMIN.email,
        MIHENK_ADMIN_PASSWORD: E2E_ADMIN.password,
        MIHENK_PUBLIC_BASE_URL: `http://127.0.0.1:${API_PORT}`,
        MIHENK_TARGET_ALLOWLIST: "127.0.0.1",
        MIHENK_DEMO_AGENT_URL: `http://127.0.0.1:${AGENT_PORT}`,
      },
    },
    {
      command: `npm run build && npm run start -- -H 127.0.0.1 -p ${PANEL_PORT}`,
      url: `http://127.0.0.1:${PANEL_PORT}/login`,
      timeout: 180_000,
      reuseExistingServer: false,
      env: { MIHENK_API_URL: `http://127.0.0.1:${API_PORT}`, NEXT_TELEMETRY_DISABLED: "1" },
    },
  ],
});
