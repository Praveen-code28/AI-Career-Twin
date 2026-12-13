import { expect, test } from '@playwright/test'

test('proxies API traffic to the isolated testing server', async ({ page }) => {
  const response = await page.request.get('/api/v1/health')
  expect(response.status()).toBe(200)
  expect((await response.json()).environment).toBe('testing')
})
