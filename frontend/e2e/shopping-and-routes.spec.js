import { test, expect } from '@playwright/test'

test.describe('Catalog, Cart & Key Pages', () => {
  test('filters in-stock products, adds one to cart, and verifies cart page', async ({ page }) => {
    await page.goto('/category/all')

    const cards = page.locator('.jarir-product-card')
    await expect(cards.first()).toBeVisible({ timeout: 15000 })

    const inStockCheckbox = page.locator('.sidebar-col').getByLabel('متوفر في المخزون فقط')
    await inStockCheckbox.check()

    const enabledAddButton = page.locator('button.add-to-cart:not([disabled])').first()
    await expect(enabledAddButton).toBeVisible({ timeout: 15000 })
    await enabledAddButton.click()

    await expect(enabledAddButton).toContainText('تمت الإضافة')

    await page.goto('/cart')
    await expect(page.locator('#cart-page')).toBeVisible()
    await expect(page.locator('.cart-item-row').first()).toBeVisible()
    await expect(page.getByText('سلتك فارغة')).toHaveCount(0)
  })

  test('renders track order form with order number and phone inputs', async ({ page }) => {
    await page.goto('/track')

    await expect(page.getByRole('heading', { name: 'تتبع حالة ومسار طلبك' })).toBeVisible()
    await expect(page.locator('#field-track-number')).toBeVisible()
    await expect(page.locator('#field-track-phone')).toBeVisible()
    await expect(page.locator('#track-submit-btn')).toBeVisible()
  })

  test('redirects unauthenticated /dashboard visit to admin login page', async ({ page }) => {
    await page.goto('/dashboard')

    await expect(page).toHaveURL(/\/dashboard\/login/)
    await expect(page.getByRole('heading', { name: 'لوحة تحكم المتجر' })).toBeVisible()
    await expect(page.getByRole('button', { name: 'دخول إلى لوحة التحكم' })).toBeVisible()
  })
})
