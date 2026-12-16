import { describe, it, expect, vi, beforeEach } from 'vitest'
import { render, screen, waitFor, fireEvent } from '@testing-library/react'
import { UIProvider } from '../context/UIContext'
import { DashboardPage } from '../pages/DashboardPage'

const mockDashboard = {
  kpis: {
    total_projects: 2,
    total_test_cases: 14,
    total_executions: 6,
    passed_tests: 25,
    failed_tests: 3,
    skipped_tests: 1,
    test_success_percentage: 86.2,
    automation_percentage: 78.5,
    test_coverage_percentage: 88.5,
    open_bugs: 2,
    total_bugs: 4,
  },
  recent_executions: [
    {
      id: 1,
      name: 'Nightly Smoke #44',
      framework: 'pytest',
      status: 'completed',
      total_tests: 10,
      passed_tests: 10,
      failed_tests: 0,
      duration_seconds: 1.4,
      created_at: '2026-12-16T10:00:00Z',
    },
  ],
  execution_trend: [{ name: 'Smoke #44', passed: 10, failed: 0, skipped: 0, pass_rate: 100 }],
  bug_severity_distribution: [{ name: 'critical', value: 1 }],
  coverage_trend: [{ label: '12-16', line_coverage: 88.5, branch_coverage: 82.0 }],
}

describe('DashboardPage Telemetry & Filtering', () => {
  beforeEach(() => {
    vi.restoreAllMocks()
  })

  it('renders KPI cards, execution history, and handles project filter changes', async () => {
    const fetchMock = vi.fn().mockImplementation((url: string) => {
      if (url.includes('/projects')) {
        return Promise.resolve({
          ok: true,
          status: 200,
          json: async () => [
            { id: 1, name: 'FinCore Gateway', key: 'FIN', status: 'active', member_count: 4, test_case_count: 8, open_bug_count: 1, pass_rate: 90 },
          ],
        })
      }
      return Promise.resolve({ ok: true, status: 200, json: async () => mockDashboard })
    })
    globalThis.fetch = fetchMock as unknown as typeof fetch

    render(
      <UIProvider>
        <DashboardPage />
      </UIProvider>
    )

    await waitFor(() => {
      expect(screen.getByText(/Enterprise Quality Dashboard/i)).toBeInTheDocument()
    })
    expect(screen.getByText('86.2%')).toBeInTheDocument()
    expect(screen.getByText('Nightly Smoke #44')).toBeInTheDocument()

    const select = screen.getByRole('combobox')
    fireEvent.change(select, { target: { value: '1' } })

    await waitFor(() => {
      expect(fetchMock).toHaveBeenCalledWith('/api/v1/dashboard?project_id=1', expect.anything())
    })
  })
})
