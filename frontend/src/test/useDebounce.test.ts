import { describe, it, expect, vi } from 'vitest'
import { renderHook, act } from '@testing-library/react'
import { useDebounce } from '../hooks/useDebounce'

describe('useDebounce Hook', () => {
  it('delays updating debounced value until timeout expires', () => {
    vi.useFakeTimers()
    const { result, rerender } = renderHook(({ val }) => useDebounce(val, 250), {
      initialProps: { val: 'initial' },
    })

    expect(result.current).toBe('initial')
    rerender({ val: 'updated' })
    expect(result.current).toBe('initial')

    act(() => {
      vi.advanceTimersByTime(250)
    })
    expect(result.current).toBe('updated')
    vi.useRealTimers()
  })
})
