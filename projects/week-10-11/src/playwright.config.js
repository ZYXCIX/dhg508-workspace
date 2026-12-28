import { defineConfig } from '@playwright/test';
import path from 'node:path';
import { fileURLToPath } from 'node:url';

const SRC_ROOT = path.dirname(fileURLToPath(import.meta.url));
const PROJECT_ROOT = path.resolve(SRC_ROOT, '..');
const PORT = Number(process.env.E2E_PORT || 4173);
const PROD_URL = process.env.PROD_URL;
const baseURL = PROD_URL || `http://127.0.0.1:${PORT}`;

export default defineConfig({
  testDir: path.join(PROJECT_ROOT, 'tests', 'e2e'),
  timeout: 360_000,
  expect: { timeout: 20_000 },
  fullyParallel: false,
  workers: 1,
  retries: 0,
  reporter: [['list']],
  use: {
    baseURL,
    viewport: { width: 1440, height: 900 },
    deviceScaleFactor: 1,
    trace: 'off',
    screenshot: 'off',
    video: 'off',
    launchOptions: {
      channel: process.env.PW_CHANNEL || 'chromium',
      args: ['--use-angle=swiftshader', '--enable-unsafe-swiftshader', '--ignore-gpu-blocklist'],
    },
  },
  webServer: PROD_URL ? undefined : {
    command: 'node scripts/serve.mjs',
    cwd: SRC_ROOT,
    url: baseURL,
    reuseExistingServer: true,
    timeout: 30_000,
    env: { ...process.env, PORT: String(PORT) },
  },
});
