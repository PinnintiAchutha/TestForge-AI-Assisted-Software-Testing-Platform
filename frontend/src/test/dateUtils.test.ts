import { describe, it, expect } from 'vitest'
import { formatDurationMs, formatShortDate, hoursSinceIso } from '../utils/dateUtils'

describe('dateUtils', () => {
  it('formats durations across ms, seconds, and minutes', () => {
    expect(formatDurationMs(-5)).toBe('0ms')
    expect(formatDurationMs(420)).toBe('420ms')
    expect(formatDurationMs(2345)).toBe('2.35s')
    expect(formatDurationMs(125000)).toBe('2m 5s')
  })

  it('computes elapsed hours and formats ISO dates', () => {
    const now = Date.parse('2026-12-17T12:00:00Z')
    expect(hoursSinceIso('2026-12-17T09:30:00Z', now)).toBe(2.5)
    expect(hoursSinceIso('invalid', now)).toBe(0)
    expect(formatShortDate('2026-12-17T09:30:00Z')).toBe('2026-12-17')
    expect(formatShortDate('')).toBe('—')
  })
})
