/**
 * Client-side CSV and JSON download builders with formula injection protection.
 */

export function sanitizeCellForCsv(value: unknown): string {
  const str = value === null || value === undefined ? '' : String(value)
  const safe = /^[=+\-@\t\r]/.test(str) ? `'${str}` : str
  if (/[",\n\r]/.test(safe)) {
    return `"${safe.replace(/"/g, '""')}"`
  }
  return safe
}

export function buildCsvDocument(headers: string[], rows: unknown[][]): string {
  const headerLine = headers.map((h) => sanitizeCellForCsv(h)).join(',')
  const bodyLines = rows.map((row) => row.map((cell) => sanitizeCellForCsv(cell)).join(','))
  return [headerLine, ...bodyLines].join('\n')
}

export function safeFileSlug(rawName: string): string {
  return (
    rawName
      .trim()
      .toLowerCase()
      .replace(/[^a-z0-9]+/g, '-')
      .replace(/^-+|-+$/g, '') || 'export'
  )
}
