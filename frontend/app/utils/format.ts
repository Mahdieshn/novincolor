// Prices arrive as integer toman. Formatting (Persian digits, separators) is a UI job.
export function formatToman(value: number): string {
  return `${new Intl.NumberFormat('fa-IR').format(value)} تومان`
}

export function formatNumber(value: number): string {
  return new Intl.NumberFormat('fa-IR').format(value)
}

// Accepts Persian/Arabic-Indic digits typed by the user and returns Latin digits.
export function toLatinDigits(value: string): string {
  return value
    .replace(/[۰-۹]/g, (d) => String(d.charCodeAt(0) - 0x06f0))
    .replace(/[٠-٩]/g, (d) => String(d.charCodeAt(0) - 0x0660))
}

export function productPath(slug: string): string {
  return `/product/${encodeURIComponent(slug)}`
}

export function categoryPath(slug: string): string {
  return `/product-category/${encodeURIComponent(slug)}`
}

export function brandPath(slug: string): string {
  return `/brand/${encodeURIComponent(slug)}`
}

// Jalali date, fixed to Tehran time so the server render and the browser always agree.
export function formatDate(iso: string, dateStyle: 'short' | 'medium' = 'medium'): string {
  return new Intl.DateTimeFormat('fa-IR-u-ca-persian', { dateStyle, timeZone: 'Asia/Tehran' }).format(new Date(iso))
}
