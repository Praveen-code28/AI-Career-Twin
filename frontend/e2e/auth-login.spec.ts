import { randomUUID } from 'node:crypto'
import { expect, test } from '@playwright/test'

const apiUrl = 'http://127.0.0.1:8123/api/v1'

test('rejects invalid credentials and then signs in successfully', async ({ page, request }) => {
  const email = `e2e-${randomUUID()}@example.test`
  const password = 'Strong-Test-Password-123!'
  const registration = await request.post(`${apiUrl}/auth/register`, {
    data: { email, password, full_name: 'E2E Login User' },
  })
  expect(registration.status()).toBe(201)
  const directLogin = await request.post(`${apiUrl}/auth/login`, { data: { email, password } })
  expect(directLogin.status(), await directLogin.text()).toBe(200)

  await page.goto('/sign-in')
  await page.getByLabel('Email').fill(email)
  await page.getByLabel('Password').fill('incorrect-password')
  await page.getByRole('button', { name: 'Sign in' }).click()
  await expect(page.getByRole('alert')).toContainText('Invalid email or password.')

  await page.getByLabel('Password').fill(password)
  await page.getByRole('button', { name: 'Sign in' }).click()
  await expect(page).toHaveURL(/\/dashboard$/)
  await expect(page.getByRole('heading', { name: /Good morning, E2E/ })).toBeVisible()
})
