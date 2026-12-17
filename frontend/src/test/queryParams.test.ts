import { describe, it, expect } from 'vitest'
import { buildQueryString } from '../utils/queryParams'

describe('buildQueryString Utility', () => {
  it('omits empty, null, and undefined values', () => {
    expect(buildQueryString({ project_id: 1, status: '', search: undefined, active: true })).toBe(
      '?project_id=1&active=true'
    )
    expect(buildQueryString({ status: '' })).toBe('')
  })
})
