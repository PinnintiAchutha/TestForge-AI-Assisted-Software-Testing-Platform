import { describe, it, expect } from 'vitest'
import {
  evaluatePasswordStrength,
  isValidHttpUrl,
  isValidJsonText,
  normalizeProjectKey,
} from '../utils/validators'

describe('Frontend Input Validators', () => {
  it('normalizes project keys and validates URLs', () => {
    expect(normalizeProjectKey(' fin core 01! ')).toBe('FINCORE01')
    expect(isValidHttpUrl('https://api.testforge.io/health')).toBe(true)
    expect(isValidHttpUrl('javascript:alert(1)')).toBe(false)
  })

  it('validates JSON payloads and password complexity', () => {
    expect(isValidJsonText('{"status":"ok"}')).toBe(true)
    expect(isValidJsonText('{bad')).toBe(false)
    expect(evaluatePasswordStrength('StrongPass@2026').strong).toBe(true)
    expect(evaluatePasswordStrength('weak').strong).toBe(false)
  })
})
