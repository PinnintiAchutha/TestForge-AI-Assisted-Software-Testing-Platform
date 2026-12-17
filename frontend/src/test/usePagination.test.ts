import { describe, it, expect } from 'vitest'
import { renderHook, act } from '@testing-library/react'
import { usePagination } from '../hooks/usePagination'

describe('usePagination Hook', () => {
  it('paginates arrays and clamps page bounds', () => {
    const data = Array.from({ length: 25 }, (_, i) => i + 1)
    const { result } = renderHook(() => usePagination(data, 10))

    expect(result.current.totalPages).toBe(3)
    expect(result.current.pageItems).toEqual([1, 2, 3, 4, 5, 6, 7, 8, 9, 10])

    act(() => result.current.nextPage())
    expect(result.current.page).toBe(2)
    expect(result.current.pageItems[0]).toBe(11)

    act(() => result.current.setPage(3))
    expect(result.current.pageItems).toEqual([21, 22, 23, 24, 25])

    act(() => result.current.nextPage())
    expect(result.current.page).toBe(3)
  })
})
