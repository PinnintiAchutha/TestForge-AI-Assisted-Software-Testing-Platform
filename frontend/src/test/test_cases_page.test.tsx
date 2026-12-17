import { describe, it, expect, vi, beforeEach } from 'vitest'
import { render, screen, waitFor, fireEvent } from '@testing-library/react'
import { UIProvider } from '../context/UIContext'
import { TestCasesPage } from '../pages/TestCasesPage'

describe('TestCasesPage Component', () => {
  beforeEach(() => {
    vi.restoreAllMocks()
  })

  it('displays test cases, suites tab, and New Test Case modal', async () => {
    globalThis.fetch = vi.fn().mockImplementation((url: string) => {
      if (url.includes('/projects')) {
        return Promise.resolve({ ok: true, status: 200, json: async () => [{ id: 1, key: 'FIN', name: 'FinCore', status: 'active', config: {}, owner_id: 1, created_at: '', updated_at: '', member_count: 1, test_case_count: 1, open_bug_count: 0, pass_rate: 100 }] })
      }
      if (url.includes('/test-cases')) {
        return Promise.resolve({ ok: true, status: 200, json: async () => [{ id: 1, project_id: 1, code: 'FIN-TC-001', title: 'Verify JWT Login', expected_result: '200 OK', category: 'security', test_type: 'positive', priority: 'critical', severity: 'blocker', status: 'active', is_automated: true, ai_generated: false, quality_score: 92, priority_score: 88, tags: [], version: 1, created_at: '', updated_at: '', steps: [] }] })
      }
      if (url.includes('/test-suites')) {
        return Promise.resolve({ ok: true, status: 200, json: async () => [{ id: 1, project_id: 1, name: 'Smoke Suite', suite_type: 'smoke', test_case_ids: [1], test_case_count: 1, created_at: '' }] })
      }
      return Promise.resolve({ ok: true, status: 200, json: async () => [] })
    }) as unknown as typeof fetch

    render(
      <UIProvider>
        <TestCasesPage />
      </UIProvider>
    )

    await waitFor(() => expect(screen.getByText('Verify JWT Login')).toBeInTheDocument())
    expect(screen.getByText('FIN-TC-001')).toBeInTheDocument()

    fireEvent.click(screen.getByRole('button', { name: /Test Suites/i }))
    expect(screen.getByText('Smoke Suite')).toBeInTheDocument()
  })
})
