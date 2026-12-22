import { randomUUID } from 'node:crypto'
import { expect, test } from '@playwright/test'

test('registers a user and opens the first onboarding step', async ({ page }) => {
  const email = `e2e-${randomUUID()}@example.test`

  await page.goto('/sign-up')
  await page.getByLabel('Full Name').fill('E2E CareerTwin')
  await page.getByLabel('Email').fill(email)
  await page.getByLabel('Password', { exact: true }).fill('Strong-Test-Password-123!')
  await page.getByLabel('Confirm Password').fill('Strong-Test-Password-123!')
  await page.getByRole('checkbox').check()
  const registrationResponsePromise = page.waitForResponse((response) =>
    response.url().endsWith('/api/v1/auth/register') && response.request().method() === 'POST'
  )
  await page.getByRole('button', { name: 'Create account' }).click()
  const registrationResponse = await registrationResponsePromise
  expect(registrationResponse.status()).toBe(201)

  await expect(page).toHaveURL(/\/onboarding\/career-goals$/)
  await expect(page.getByRole('heading', { name: 'Career Goals' })).toBeVisible()

  const token = await page.evaluate(() => localStorage.getItem('careertwin_access_token'))
  expect(token).toBeTruthy()
  const response = await page.request.get('http://127.0.0.1:8123/api/v1/auth/me', {
    headers: { Authorization: `Bearer ${token}` },
  })
  expect(response.status(), await response.text()).toBe(200)
  expect((await response.json()).email).toBe(email)
})
