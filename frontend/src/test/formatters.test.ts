import { describe, it, expect } from 'vitest'
import { escapeCsvCell, formatDurationMs, formatPercent, truncateText } from '../utils/formatters'

describe('Frontend Formatters', () => {
  it('formats durations cleanly in ms and seconds', () => {
    expect(formatDurationMs(245)).toBe('245ms')
    expect(formatDurationMs(1540)).toBe('1.54s')
    expect(formatDurationMs(-5)).toBe('0ms')
  })

  it('formats percentages, escapes CSV cells, and truncates long strings', () => {
    expect(formatPercent(88.46)).toBe('88.5%')
    expect(escapeCsvCell('hello, "world"')).toBe('"hello, ""world"""')
    expect(truncateText('abcdefghij', 7)).toBe('abcd...')
  })
})
