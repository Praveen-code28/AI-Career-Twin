import { randomUUID } from 'node:crypto'
import { expect, test } from '@playwright/test'

const apiUrl = 'http://127.0.0.1:8123/api/v1'

test('updates profile settings and reloads the persisted values', async ({ page, request }) => {
  const email = `e2e-${randomUUID()}@example.test`
  const registration = await request.post(`${apiUrl}/auth/register`, {
    data: {
      email,
      password: 'Strong-Test-Password-123!',
      full_name: 'E2E Profile User',
    },
  })
  expect(registration.status()).toBe(201)
  const { access_token: token } = await registration.json()
  const identity = await request.get(`${apiUrl}/auth/me`, {
    headers: { Authorization: `Bearer ${token}` },
  })
  expect(identity.status()).toBe(200)

  await page.addInitScript((accessToken: string) => {
    localStorage.setItem('careertwin_access_token', accessToken)
  }, token)
  await page.goto('/settings/profile')

  await expect(page.getByRole('heading', { name: 'Profile Settings' })).toBeVisible()
  await expect(page.getByRole('button', { name: 'Save Changes' })).toBeEnabled()
  await page.getByLabel('Professional Headline').fill('Senior Test Engineer')
  await page.getByLabel('Location').fill('Remote')
  await page.getByLabel('Target Role').fill('Quality Engineering Lead')
  await page.getByLabel('Years of Experience').fill('8')
  await page.getByRole('button', { name: 'Save Changes' }).click()
  await expect(page.getByRole('alert')).toContainText('Profile updated')

  const profileResponse = await request.get(`${apiUrl}/profile`, {
    headers: { Authorization: `Bearer ${token}` },
  })
  expect(profileResponse.status()).toBe(200)
  const profile = await profileResponse.json()
  expect(profile).toMatchObject({
    headline: 'Senior Test Engineer',
    location: 'Remote',
    target_role: 'Quality Engineering Lead',
    years_experience: 8,
  })

  await page.reload()
  await expect(page.getByLabel('Professional Headline')).toHaveValue('Senior Test Engineer')
  await expect(page.getByLabel('Location')).toHaveValue('Remote')
  await expect(page.getByLabel('Target Role')).toHaveValue('Quality Engineering Lead')
  await expect(page.getByLabel('Years of Experience')).toHaveValue('8')
})
