import { describe, it, expect, vi, beforeEach } from 'vitest'
import { render, screen, waitFor, fireEvent } from '@testing-library/react'
import { UIProvider } from '../context/UIContext'
import { DataDrivenPage } from '../pages/DataDrivenPage'

describe('DataDrivenPage Actions', () => {
  beforeEach(() => {
    vi.restoreAllMocks()
  })

  it('loads projects, displays synthetic dataset generator, and triggers generation', async () => {
    const fetchMock = vi.fn().mockImplementation((url: string, opts?: RequestInit) => {
      if (url.includes('/projects')) {
        return Promise.resolve({
          ok: true,
          status: 200,
          json: async () => [{ id: 1, name: 'Core API', key: 'CORE', status: 'active' }],
        })
      }
      if (url.includes('/data-driven/datasets/generate-synthetic') && opts?.method === 'POST') {
        return Promise.resolve({
          ok: true,
          status: 200,
          json: async () => ({ dataset_id: 99, row_count: 8 }),
        })
      }
      return Promise.resolve({ ok: true, status: 200, json: async () => [] })
    })
    globalThis.fetch = fetchMock as unknown as typeof fetch

    render(
      <UIProvider>
        <DataDrivenPage />
      </UIProvider>
    )

    await waitFor(() => expect(screen.getByDisplayValue('Transfer Boundary Matrix')).toBeInTheDocument())
    const submitBtn = screen.getByRole('button', { name: /Generate Dataset/i })
    fireEvent.click(submitBtn)

    await waitFor(() => {
      expect(fetchMock).toHaveBeenCalledWith(
        expect.stringContaining('/data-driven/datasets/generate-synthetic'),
        expect.objectContaining({ method: 'POST' })
      )
    })
  })
})
