import { describe, it, expect, vi, beforeEach } from 'vitest'
import { render, screen, waitFor, fireEvent } from '@testing-library/react'
import { UIProvider } from '../context/UIContext'
import { BugsPage } from '../pages/BugsPage'

describe('BugsPage Component', () => {
  beforeEach(() => {
    vi.restoreAllMocks()
  })

  it('displays bugs, opens details, and switches to AI Failure Radar tab', async () => {
    const fetchMock = vi.fn().mockImplementation((url: string) => {
      if (url.includes('/projects')) {
        return Promise.resolve({
          ok: true,
          status: 200,
          json: async () => [{ id: 1, name: 'FinCore', key: 'FIN', status: 'active', config: {}, owner_id: 1, created_at: '', updated_at: '', member_count: 2, test_case_count: 4, open_bug_count: 1, pass_rate: 80 }],
        })
      }
      if (url.includes('/bugs')) {
        return Promise.resolve({
          ok: true,
          status: 200,
          json: async () => [
            {
              id: 1,
              project_id: 1,
              bug_key: 'FIN-BUG-0001',
              title: 'Decimal rounding mismatch',
              description: 'Precision drift on fee',
              status: 'open',
              severity: 'critical',
              priority: 'urgent',
              category: 'assertion_mismatch',
              root_cause_suggestion: 'Use Decimal ROUND_HALF_UP',
              debugging_steps: ['Switch float to Decimal'],
              is_flaky_suspected: false,
              created_at: '',
              comments: [],
              status_history: [],
              attachments: [],
            },
          ],
        })
      }
      if (url.includes('/ai/analyze-bugs')) {
        return Promise.resolve({
          ok: true,
          status: 200,
          json: async () => ({
            total_failures_analyzed: 2,
            unique_failure_patterns: 1,
            recurring_patterns: [],
            flaky_tests: [],
          }),
        })
      }
      return Promise.resolve({ ok: true, status: 200, json: async () => [] })
    })
    globalThis.fetch = fetchMock as unknown as typeof fetch

    render(
      <UIProvider>
        <BugsPage />
      </UIProvider>
    )

    await waitFor(() => expect(screen.getByText('Decimal rounding mismatch')).toBeInTheDocument())
    fireEvent.click(screen.getByText('Decimal rounding mismatch'))
    expect(screen.getByText(/Use Decimal ROUND_HALF_UP/i)).toBeInTheDocument()

    fireEvent.click(screen.getByRole('button', { name: /AI Failure & Flaky Radar/i }))
    expect(screen.getByText(/Recurring Failure Patterns/i)).toBeInTheDocument()
  })
})
