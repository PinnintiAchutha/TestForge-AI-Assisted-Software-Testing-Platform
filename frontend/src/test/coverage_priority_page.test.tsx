import { describe, it, expect, vi, beforeEach } from 'vitest'
import { render, screen, waitFor } from '@testing-library/react'
import { UIProvider } from '../context/UIContext'
import { CoveragePriorityPage } from '../pages/CoveragePriorityPage'

describe('CoveragePriorityPage Component', () => {
  beforeEach(() => {
    vi.restoreAllMocks()
  })

  it('displays latest coverage.py metrics and module breakdown', async () => {
    globalThis.fetch = vi.fn().mockImplementation((url: string) => {
      if (url.includes('/projects')) {
        return Promise.resolve({ ok: true, status: 200, json: async () => [{ id: 1, key: 'FIN', name: 'FinCore', repository_path: 'sample_projects/calculator_service', status: 'active', config: {}, owner_id: 1, created_at: '', updated_at: '', member_count: 1, test_case_count: 1, open_bug_count: 0, pass_rate: 100 }] })
      }
      if (url.includes('/coverage/project')) {
        return Promise.resolve({
          ok: true,
          status: 200,
          json: async () => [
            {
              id: 1,
              project_id: 1,
              target_path: 'sample_projects/calculator_service',
              line_coverage: 88.5,
              branch_coverage: 82.0,
              total_statements: 100,
              covered_statements: 88,
              missing_statements: 12,
              module_breakdown: [{ module: 'calculator.py', statements: 60, covered_lines: 56, missing_lines: 4, line_coverage: 93.3, missing_line_numbers: [12] }],
              uncovered_modules: [],
              recommendations: ['Add branch tests'],
              created_at: '',
            },
          ],
        })
      }
      return Promise.resolve({ ok: true, status: 200, json: async () => [] })
    }) as unknown as typeof fetch

    render(
      <UIProvider>
        <CoveragePriorityPage />
      </UIProvider>
    )

    await waitFor(() => expect(screen.getByText('88.5%')).toBeInTheDocument())
    expect(screen.getByText('82%')).toBeInTheDocument()
    expect(screen.getByText('calculator.py')).toBeInTheDocument()
  })
})
