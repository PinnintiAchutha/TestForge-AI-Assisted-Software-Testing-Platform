import { describe, it, expect, beforeEach } from 'vitest'
import { renderHook, act } from '@testing-library/react'
import { useLocalStorage } from '../hooks/useLocalStorage'

describe('useLocalStorage', () => {
  beforeEach(() => {
    window.localStorage.clear()
  })

  it('persists updates and supports removal reset', () => {
    const { result } = renderHook(() => useLocalStorage('tf_test_pref', { dense: false }))
    expect(result.current[0]).toEqual({ dense: false })

    act(() => {
      result.current[1]({ dense: true })
    })
    expect(result.current[0]).toEqual({ dense: true })
    expect(JSON.parse(window.localStorage.getItem('tf_test_pref') || '{}')).toEqual({ dense: true })

    act(() => {
      result.current[2]()
    })
    expect(result.current[0]).toEqual({ dense: false })
    expect(window.localStorage.getItem('tf_test_pref')).toBeNull()
  })
})
