/**
 * Date and duration formatting helpers for execution timelines and SLA badges.
 */

export function formatDurationMs(durationMs: number): string {
  if (!Number.isFinite(durationMs) || durationMs < 0) return '0ms'
  if (durationMs < 1000) return `${Math.round(durationMs)}ms`
  const seconds = durationMs / 1000
  if (seconds < 60) return `${seconds.toFixed(2)}s`
  const mins = Math.floor(seconds / 60)
  const remSec = Math.round(seconds % 60)
  return `${mins}m ${remSec}s`
}

export function hoursSinceIso(isoString: string, nowMs: number = Date.now()): number {
  const parsed = Date.parse(isoString)
  if (Number.isNaN(parsed)) return 0
  return Math.max(0, Number(((nowMs - parsed) / 3_600_000).toFixed(2)))
}

export function formatShortDate(isoString: string): string {
  if (!isoString) return '—'
  const date = new Date(isoString)
  if (Number.isNaN(date.getTime())) return '—'
  return date.toISOString().slice(0, 10)
}
