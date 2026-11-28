const LEGACY_CURRENCY_CODES: Record<string, string> = {
  'ر.س.': 'SAR',
  'ر.س': 'SAR',
  'ر.ي': 'YER',
  'ر.ي.': 'YER',
}

export function currencyCode(value: string | null | undefined): string {
  const raw = value ? String(value) : 'SAR'
  const candidate = LEGACY_CURRENCY_CODES[raw] || raw.trim().toUpperCase()
  return /^[A-Z]{3}$/.test(candidate) ? candidate : 'SAR'
}

export function formatCurrency(
  value: number | string | null | undefined,
  currency = 'SAR',
  locale = 'ar'
): string {
  if (value === null || value === undefined || value === '') return '—'
  const amount = Number(value)
  if (!Number.isFinite(amount)) return '—'
  const curr = currencyCode(currency)
  const maxDigits = curr === 'YER' ? 0 : 2
  return new Intl.NumberFormat(locale, {
    style: 'currency',
    currency: curr,
    maximumFractionDigits: maxDigits,
  }).format(amount)
}
