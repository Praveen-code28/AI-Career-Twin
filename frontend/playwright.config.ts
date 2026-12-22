import { defineConfig, devices } from '@playwright/test'

const apiUrl = 'http://127.0.0.1:8123'
const pythonCommand = process.env.CAREERTWIN_PYTHON || 'python'
const testDataDir = process.env.CAREERTWIN_E2E_DATA_DIR
if (!testDataDir) {
  throw new Error('Run browser tests with `npm run test:e2e` to isolate and clean test data.')
}

export default defineConfig({
  testDir: './e2e',
  fullyParallel: true,
  forbidOnly: !!process.env.CI,
  retries: 0,
  reporter: 'list',
  use: {
    baseURL: 'http://127.0.0.1:4173',
    trace: 'retain-on-failure',
    ...devices['Desktop Chrome'],
  },
  webServer: [
    {
      command: `${pythonCommand} e2e/start_api.py`,
      url: `${apiUrl}/docs`,
      reuseExistingServer: false,
      timeout: 120_000,
    },
    {
      command: 'npm run dev -- --host 127.0.0.1 --port 4173 --strictPort',
      url: 'http://127.0.0.1:4173',
      reuseExistingServer: false,
      timeout: 120_000,
      env: {
        VITE_API_BASE_URL: '/api/v1',
        VITE_API_PROXY_TARGET: apiUrl,
        CAREERTWIN_E2E_DATA_DIR: testDataDir,
      },
    },
  ],
})
