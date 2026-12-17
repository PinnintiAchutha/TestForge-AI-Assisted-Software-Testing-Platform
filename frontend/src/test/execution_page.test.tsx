import { describe, it, expect, vi, beforeEach } from 'vitest'
import { render, screen, waitFor, fireEvent } from '@testing-library/react'
import { UIProvider } from '../context/UIContext'
import { ExecutionPage } from '../pages/ExecutionPage'

describe('ExecutionPage Component', () => {
  beforeEach(() => {
    vi.restoreAllMocks()
  })

  it('renders execution scripts, history, and opens Add Script modal', async () => {
    globalThis.fetch = vi.fn().mockImplementation((url: string) => {
      if (url.includes('/projects')) {
        return Promise.resolve({ ok: true, status: 200, json: async () => [{ id: 1, key: 'FIN', name: 'FinCore', status: 'active', config: {}, owner_id: 1, created_at: '', updated_at: '', member_count: 1, test_case_count: 1, open_bug_count: 0, pass_rate: 100 }] })
      }
      if (url.includes('/execution/scripts')) {
        return Promise.resolve({ ok: true, status: 200, json: async () => [{ id: 1, project_id: 1, name: 'test_ledger', framework: 'pytest', script_content: 'assert True', timeout_seconds: 30, is_validated: true, created_at: '' }] })
      }
      if (url.includes('/execution/runs')) {
        return Promise.resolve({ ok: true, status: 200, json: async () => [{ id: 1, project_id: 1, name: 'Smoke Run #1', trigger_type: 'manual', framework: 'pytest', status: 'completed', parallel_workers: 1, timeout_seconds: 60, total_tests: 1, passed_tests: 1, failed_tests: 0, skipped_tests: 0, duration_seconds: 0.5, execution_log: '1 passed', created_at: '', results: [] }] })
      }
      return Promise.resolve({ ok: true, status: 200, json: async () => [] })
    }) as unknown as typeof fetch

    render(
      <UIProvider>
        <ExecutionPage />
      </UIProvider>
    )

    await waitFor(() => expect(screen.getByText('test_ledger')).toBeInTheDocument())
    expect(screen.getAllByText('Smoke Run #1').length).toBeGreaterThanOrEqual(1)

    fireEvent.click(screen.getByRole('button', { name: /Add Script/i }))
    expect(screen.getByText(/Add Automated Test Script/i)).toBeInTheDocument()
  })
})
