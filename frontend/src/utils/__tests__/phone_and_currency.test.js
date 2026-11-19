import { describe, it, expect } from 'vitest'
import { isValidPhoneNumber, normalizePhoneNumber } from '../phone'
import { formatCurrency, currencyCode } from '../currency'

describe('Yemen Phone and Currency Utilities', () => {
  it('validates and normalizes Yemeni phone numbers correctly', () => {
    // International format
    expect(isValidPhoneNumber('+967777123456', 'YE')).toBe(true)
    expect(normalizePhoneNumber('+967777123456', 'YE')).toBe('+967777123456')

    // Local national formats (7XXXXXXXX or 07XXXXXXXX)
    expect(isValidPhoneNumber('777123456', 'YE')).toBe(true)
    expect(normalizePhoneNumber('777123456', 'YE')).toBe('+967777123456')
    expect(isValidPhoneNumber('0777123456', 'YE')).toBe(true)
    expect(normalizePhoneNumber('0777123456', 'YE')).toBe('+967777123456')

    // Arabic-Indic digits
    expect(isValidPhoneNumber('٠٧٧٧١٢٣٤٥٦', 'YE')).toBe(true)
    expect(normalizePhoneNumber('٠٧٧٧١٢٣٤٥٦', 'YE')).toBe('+967777123456')

    // Invalid numbers
    expect(isValidPhoneNumber('12345', 'YE')).toBe(false)
    expect(() => normalizePhoneNumber('12345', 'YE')).toThrow()
  })

  it('formats YER currency with 0 decimal places and correct symbol', () => {
    expect(currencyCode('YER')).toBe('YER')
    expect(currencyCode('ر.ي')).toBe('YER')

    const formatted = formatCurrency(5000, 'YER')
    expect(formatted).toContain('5,000')
    // No decimal cents (.00) for Yemeni Rial
    expect(formatted).not.toContain('.00')
  })
})
