import { describe, it, expect, vi, beforeEach } from 'vitest'
import { render, screen, waitFor } from '@testing-library/react'
import { UIProvider } from '../context/UIContext'
import { ReportsPage } from '../pages/ReportsPage'

describe('ReportsPage Component', () => {
  beforeEach(() => {
    vi.restoreAllMocks()
  })

  it('lists generated reports with quality grade', async () => {
    globalThis.fetch = vi.fn().mockImplementation((url: string) => {
      if (url.includes('/projects')) {
        return Promise.resolve({ ok: true, status: 200, json: async () => [] })
      }
      if (url.includes('/reports')) {
        return Promise.resolve({
          ok: true,
          status: 200,
          json: async () => [
            {
              id: 7,
              title: 'Weekly Executive Scorecard',
              report_type: 'quality_scorecard',
              report_format: 'pdf',
              summary_data: { quality_scorecard: { overall_quality_score: 91.5, grade: 'A' } },
              created_at: '2026-12-17T08:00:00Z',
            },
          ],
        })
      }
      return Promise.resolve({ ok: true, status: 200, json: async () => [] })
    }) as unknown as typeof fetch

    render(
      <UIProvider>
        <ReportsPage />
      </UIProvider>
    )

    await waitFor(() => expect(screen.getByText('Weekly Executive Scorecard')).toBeInTheDocument())
    expect(screen.getByText('91.5 (Grade A)')).toBeInTheDocument()
  })
})
