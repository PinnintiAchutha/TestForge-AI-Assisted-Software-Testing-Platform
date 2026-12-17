import { describe, it, expect } from 'vitest'
import { getPassRateTone, getSeverityColor } from '../utils/statusColors'

describe('Status & Severity Color Helpers', () => {
  it('maps severity names to hex colors and pass rates to semantic tones', () => {
    expect(getSeverityColor('blocker')).toBe('#dc2626')
    expect(getSeverityColor('unknown')).toBe('#64748b')
    expect(getPassRateTone(95)).toBe('success')
    expect(getPassRateTone(78)).toBe('warning')
    expect(getPassRateTone(55)).toBe('danger')
  })
})
