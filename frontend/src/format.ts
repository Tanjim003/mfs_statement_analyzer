// Money is kept as integer paisa (bigint) for display, never as a float.

const integerFormatter = new Intl.NumberFormat('en-BD')
const shortDate = new Intl.DateTimeFormat('en-GB', { day: 'numeric', month: 'short' })
const longDate = new Intl.DateTimeFormat('en-GB', { day: 'numeric', month: 'short', year: 'numeric' })
const weekdayDate = new Intl.DateTimeFormat('en-GB', { weekday: 'short', day: 'numeric', month: 'short' })
const compact = new Intl.NumberFormat('en', { notation: 'compact', maximumFractionDigits: 1 })

export function toMinorUnits(value: string): bigint {
  const match = /^(-?)(\d+)(?:\.(\d{1,2}))?$/.exec(value)
  if (!match) {
    throw new Error('The API returned an invalid monetary value.')
  }

  const whole = BigInt(match[2])
  const fraction = BigInt((match[3] ?? '').padEnd(2, '0') || '0')
  const minorUnits = whole * 100n + fraction

  return match[1] === '-' ? -minorUnits : minorUnits
}

export function formatMoney(minorUnits: bigint): string {
  const sign = minorUnits < 0n ? '−' : ''
  const absolute = minorUnits < 0n ? -minorUnits : minorUnits
  const whole = absolute / 100n
  const fraction = (absolute % 100n).toString().padStart(2, '0')

  return `${sign}৳${integerFormatter.format(whole)}.${fraction}`
}

/** "1500.00" -> "৳1,500.00" */
export function money(value: string): string {
  return formatMoney(toMinorUnits(value))
}

/** "1500.00" -> "৳1,500" (no paisa; for headlines and charts) */
export function moneyWhole(value: string): string {
  const minor = toMinorUnits(value)
  const sign = minor < 0n ? '−' : ''
  const absolute = minor < 0n ? -minor : minor
  return `${sign}৳${integerFormatter.format((absolute + 50n) / 100n)}`
}

/** For chart axes only: 1500 -> "৳1.5K". Charts need numbers, display stays exact. */
export function moneyCompact(value: number): string {
  return `৳${compact.format(value)}`
}

function isoToDate(iso: string): Date {
  return new Date(`${iso}T00:00:00`)
}

export const formatShortDate = (iso: string) => shortDate.format(isoToDate(iso))
export const formatLongDate = (iso: string) => longDate.format(isoToDate(iso))
export const formatWeekdayDate = (iso: string) => weekdayDate.format(isoToDate(iso))

export function formatMonth(yyyyMm: string): string {
  return new Intl.DateTimeFormat('en-GB', { month: 'short', year: 'numeric' }).format(isoToDate(`${yyyyMm}-01`))
}

/** Statement date "05-May-24" -> "05 May 24" */
export function displayDate(date: string): string {
  return date.replaceAll('-', ' ')
}
