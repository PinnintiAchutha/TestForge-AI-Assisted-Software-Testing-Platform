import { describe, it, expect, beforeEach } from 'vitest'
import { readStorageJson, writeStorageJson } from '../utils/storage'

describe('Safe Storage Utilities', () => {
  beforeEach(() => {
    localStorage.clear()
  })

  it('writes, reads, and recovers gracefully from corrupt JSON', () => {
    expect(writeStorageJson('prefs', { theme: 'dark', pageSize: 25 })).toBe(true)
    expect(readStorageJson('prefs', { theme: 'light', pageSize: 10 })).toEqual({
      theme: 'dark',
      pageSize: 25,
    })

    localStorage.setItem('bad_json', '{broken')
    expect(readStorageJson('bad_json', { ok: false })).toEqual({ ok: false })
  })
})
