// Formatting helpers shared across the dashboard.

export function money(value, { decimals = 0 } = {}) {
  if (value == null || value === '' || Number.isNaN(Number(value))) return '—'
  const n = Number(value)
  return n.toLocaleString('en-US', {
    style: 'currency',
    currency: 'USD',
    minimumFractionDigits: decimals,
    maximumFractionDigits: decimals,
  })
}

// percent: pass a fraction (0.075 -> "7.5%") unless fromFraction is false,
// in which case the value is already a percentage (95.54 -> "95.5%").
export function percent(value, { decimals = 1, fromFraction = true } = {}) {
  if (value == null || value === '' || Number.isNaN(Number(value))) return '—'
  const n = Number(value) * (fromFraction ? 100 : 1)
  return `${n.toFixed(decimals)}%`
}

export function num(value, { decimals = 0 } = {}) {
  if (value == null || value === '' || Number.isNaN(Number(value))) return '—'
  return Number(value).toLocaleString('en-US', {
    minimumFractionDigits: decimals,
    maximumFractionDigits: decimals,
  })
}

export function dateTime(value) {
  if (!value) return '—'
  const d = new Date(value)
  if (Number.isNaN(d.getTime())) return String(value)
  return d.toLocaleString('en-US', {
    month: 'short',
    day: 'numeric',
    hour: 'numeric',
    minute: '2-digit',
  })
}

export function isUrl(value) {
  return typeof value === 'string' && /^https?:\/\//i.test(value)
}

// Pretty-print a field key like "population_growth" -> "Population growth".
export function humanize(key) {
  if (!key) return ''
  return key
    .replace(/_/g, ' ')
    .replace(/\b\w/g, (c) => c.toUpperCase())
}
