export function formatDurationMs(ms: number): string {
  if (!Number.isFinite(ms) || ms < 0) return '0ms'
  if (ms < 1000) return `${Math.round(ms)}ms`
  return `${(ms / 1000).toFixed(2)}s`
}

export function formatPercent(value: number, decimals = 1): string {
  if (!Number.isFinite(value)) return '0%'
  return `${value.toFixed(decimals)}%`
}

export function escapeCsvCell(raw: unknown): string {
  const s = raw === null || raw === undefined ? '' : String(raw)
  if (/[",\n\r]/.test(s)) {
    return `"${s.replace(/"/g, '""')}"`
  }
  return s
}

export function truncateText(text: string, maxLen = 80): string {
  if (text.length <= maxLen) return text
  return `${text.slice(0, Math.max(0, maxLen - 3))}...`
}
