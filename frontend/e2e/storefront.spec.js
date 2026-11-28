import { test, expect } from '@playwright/test'

test.describe('Storefront Core Flows', () => {
  test('loads home page in Arabic RTL without uncaught page errors', async ({ page }) => {
    const pageErrors = []
    page.on('pageerror', (err) => pageErrors.push(err.message))

    await page.goto('/')

    await expect(page.locator('html')).toHaveAttribute('dir', 'rtl')
    await expect(page.locator('html')).toHaveAttribute('lang', 'ar')
    await expect(page.locator('header.store-header')).toBeVisible()
    await expect(page.getByRole('search')).toBeVisible()
    await expect(page.locator('.why-jarir')).toBeVisible()

    expect(pageErrors).toEqual([])
  })

  test('switches language between Arabic (RTL) and English (LTR)', async ({ page }) => {
    await page.goto('/')

    const langButton = page.locator('header.store-header button', { hasText: 'EN' })
    await expect(langButton).toBeVisible()
    await langButton.click()

    await expect(page.locator('html')).toHaveAttribute('dir', 'ltr')
    await expect(page.locator('html')).toHaveAttribute('lang', 'en')

    const arButton = page.locator('header.store-header button', { hasText: 'عربي' })
    await expect(arButton).toBeVisible()
    await arButton.click()

    await expect(page.locator('html')).toHaveAttribute('dir', 'rtl')
    await expect(page.locator('html')).toHaveAttribute('lang', 'ar')
  })

  test('submitting header search navigates to catalog search results', async ({ page }) => {
    await page.goto('/')

    const searchInput = page.getByRole('searchbox')
    await searchInput.fill('Dior')
    await page.getByRole('button', { name: 'بحث', exact: true }).click()

    await expect(page).toHaveURL(/\/category\/all\?search=Dior/)
    await expect(page.locator('h1')).toContainText('جميع المنتجات')
  })

  test('displays 404 page on unknown route and returns home', async ({ page }) => {
    await page.goto('/this-page-does-not-exist-e2e')

    await expect(page.locator('.not-found-page')).toBeVisible()
    await expect(page.locator('.error-code')).toHaveText('404')
    await expect(page.getByRole('heading', { name: 'الصفحة غير موجودة' })).toBeVisible()

    await page.getByRole('link', { name: /العودة للرئيسية/ }).click()
    await expect(page).toHaveURL(/\/$/)
  })
})
