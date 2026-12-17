import { describe, it, expect } from 'vitest'
import { buildCsvDocument, safeFileSlug, sanitizeCellForCsv } from '../utils/exportHelpers'

describe('exportHelpers', () => {
  it('escapes formula prefixes and quotes in CSV cells', () => {
    expect(sanitizeCellForCsv('=1+1')).toBe("'=1+1")
    expect(sanitizeCellForCsv('hello, "qa"')).toBe('"hello, ""qa"""')
  })

  it('builds valid multi-row CSV output and clean slugs', () => {
    const csv = buildCsvDocument(['Key', 'Summary'], [
      ['TF-1', 'Auth passes'],
      ['TF-2', '+Malicious'],
    ])
    expect(csv).toContain("TF-2,'+Malicious")
    expect(safeFileSlug('Release Report v1.4!')).toBe('release-report-v1-4')
    expect(safeFileSlug('   ')).toBe('export')
  })
})
