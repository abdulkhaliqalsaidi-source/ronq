const LEGACY_CURRENCY_CODES = {
  'ر.س.': 'SAR',
  'ر.س': 'SAR',
  'ر.ي': 'YER',
  'ر.ي.': 'YER',
};

export function currencyCode(value) {
  const candidate = LEGACY_CURRENCY_CODES[value] || String(value || 'SAR').trim().toUpperCase();
  return /^[A-Z]{3}$/.test(candidate) ? candidate : 'SAR';
}

export function formatCurrency(value, currency = 'SAR', locale = 'ar') {
  const amount = Number(value);
  if (!Number.isFinite(amount)) return '—';
  const curr = currencyCode(currency);
  const maxDigits = curr === 'YER' ? 0 : 2;
  return new Intl.NumberFormat(locale, {
    style: 'currency',
    currency: curr,
    maximumFractionDigits: maxDigits,
  }).format(amount);
}
