const regionCodes = 'SA YE'
const regionNames = new Intl.DisplayNames(['ar'], { type: 'region' })

export const countryOptions = regionCodes
  .split(/\s+/)
  .map((code) => ({ code, title: regionNames.of(code) || code }))
  .sort((left, right) => {
    if (left.code === 'SA') return -1
    if (right.code === 'SA') return 1
    return left.title.localeCompare(right.title, 'ar')
  })

const countriesByCode = new Map(countryOptions.map((country) => [country.code, country.title]))

export const countryName = (code: string): string => countriesByCode.get(code) || code
