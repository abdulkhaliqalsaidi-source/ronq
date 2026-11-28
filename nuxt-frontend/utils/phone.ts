const SAUDI_NATIONAL_PHONE = /^(?:0)?5\d{8}$/
const YEMEN_NATIONAL_PHONE = /^(?:0)?7\d{8}$/
const INTERNATIONAL_PHONE = /^\+[1-9]\d{6,14}$/

export function westernDigits(value: string | number | null | undefined): string {
  return String(value ?? '').replace(/[٠-٩۰-۹]/g, (digit) =>
    digit.charCodeAt(0) >= 0x06f0
      ? String(digit.charCodeAt(0) - 0x06f0)
      : String(digit.charCodeAt(0) - 0x0660)
  )
}

export function normalizePhoneNumber(
  value: string | number | null | undefined,
  countryCode = 'SA'
): string {
  let phone = westernDigits(value).replace(/[\s().-]/g, '')
  if (phone.startsWith('00')) phone = `+${phone.slice(2)}`
  if (INTERNATIONAL_PHONE.test(phone)) return phone

  const code = String(countryCode || 'SA').toUpperCase()
  if (code === 'SA' && SAUDI_NATIONAL_PHONE.test(phone)) {
    return `+966${phone.replace(/^0/, '')}`
  }
  if (code === 'YE' && YEMEN_NATIONAL_PHONE.test(phone)) {
    return `+967${phone.replace(/^0/, '')}`
  }

  const example = code === 'YE' ? '‎+9677XXXXXXXX' : '‎+9665XXXXXXXX'
  throw new Error(`أدخل رقم الهاتف مع رمز الدولة، مثل ${example}`)
}

export function isValidPhoneNumber(
  value: string | number | null | undefined,
  countryCode = 'SA'
): boolean {
  try {
    normalizePhoneNumber(value, countryCode)
    return true
  } catch {
    return false
  }
}
