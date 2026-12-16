import { describe, it, expect, vi, beforeEach } from 'vitest'
import { render, screen, waitFor, fireEvent } from '@testing-library/react'
import { UIProvider } from '../context/UIContext'
import { AIGeneratorPage } from '../pages/AIGeneratorPage'
import { DataDrivenPage } from '../pages/DataDrivenPage'
import { CIPipelinePage } from '../pages/CIPipelinePage'
import { QualityGatesPage } from '../pages/QualityGatesPage'

const sampleProjects = [
  {
    id: 1,
    name: 'FinCore Gateway',
    key: 'FIN',
    status: 'active',
    config: {},
    owner_id: 1,
    created_at: '',
    updated_at: '',
    member_count: 4,
    test_case_count: 6,
    open_bug_count: 2,
    pass_rate: 85,
  },
]

describe('Interactive Enterprise Pages & API Integration', () => {
  beforeEach(() => {
    vi.restoreAllMocks()
  })

  it('submits requirement in AIGeneratorPage and displays generated cases', async () => {
    const fetchMock = vi.fn().mockImplementation((url: string) => {
      if (url.includes('/projects')) return Promise.resolve({ ok: true, status: 200, json: async () => sampleProjects })
      if (url.includes('/requirements')) return Promise.resolve({ ok: true, status: 200, json: async () => [] })
      if (url.includes('/ai/generate-tests')) {
        return Promise.resolve({
          ok: true,
          status: 200,
          json: async () => ({
            analysis: { primary_category: 'security', extracted_keywords: ['jwt', 'auth'], requirement_complexity: 'high', detected_constraints: [] },
            generated_test_cases: [
              {
                title: '[Positive] Verify JWT auth',
                description: 'Nominal login',
                preconditions: 'User active',
                expected_result: '200 OK',
                category: 'security',
                test_type: 'positive',
                priority: 'high',
                severity: 'critical',
                quality_score: 92,
                is_duplicate_risk: false,
                potential_duplicates: [],
                steps: [{ step_number: 1, action: 'Login', expected_result: 'Token returned' }],
              },
            ],
            coverage_suggestions: ['Add RBAC checks'],
            saved_test_cases: [{ id: 10, code: 'FIN-TC-007', title: '[Positive] Verify JWT auth' }],
          }),
        })
      }
      return Promise.resolve({ ok: true, status: 200, json: async () => [] })
    })
    globalThis.fetch = fetchMock as unknown as typeof fetch

    render(
      <UIProvider>
        <AIGeneratorPage />
      </UIProvider>
    )

    await waitFor(() => expect(screen.getByText(/AI-Assisted Test Case Generator/i)).toBeInTheDocument())
    fireEvent.click(screen.getByRole('button', { name: /Analyze & Generate Tests/i }))

    await waitFor(() => {
      expect(screen.getByText(/\[Positive\] Verify JWT auth/i)).toBeInTheDocument()
      expect(screen.getByText('Add RBAC checks')).toBeInTheDocument()
    })
  })

  it('renders DataDrivenPage, CIPipelinePage, and QualityGatesPage with mocked API data', async () => {
    const fetchMock = vi.fn().mockImplementation((url: string) => {
      if (url.includes('/projects')) return Promise.resolve({ ok: true, status: 200, json: async () => sampleProjects })
      if (url.includes('/quality-gates/evaluate')) {
        return Promise.resolve({
          ok: true,
          status: 200,
          json: async () => ({
            verdict: 'PASSED',
            passed_rules: 5,
            total_rules: 5,
            checks: [{ rule: 'min_pass_rate', label: 'Pass Rate', actual: 95, threshold: '>= 85%', passed: true }],
          }),
        })
      }
      if (url.includes('/quality-gates/bug-sla')) {
        return Promise.resolve({
          ok: true,
          status: 200,
          json: async () => ({
            total_bugs: 2,
            open_bugs: 0,
            resolved_bugs: 2,
            mttr_hours: 4.5,
            sla_breached_count: 0,
            sla_at_risk_count: 0,
            breached_bugs: [],
            aging_buckets: { '<24h': 0, '1-3d': 0, '3-7d': 0, '>7d': 0 },
          }),
        })
      }
      if (url.includes('/ci/github-actions')) {
        return Promise.resolve({ ok: true, status: 200, json: async () => ({ yaml: 'name: TestForge QA' }) })
      }
      return Promise.resolve({ ok: true, status: 200, json: async () => [] })
    })
    globalThis.fetch = fetchMock as unknown as typeof fetch

    const { unmount } = render(
      <UIProvider>
        <DataDrivenPage />
      </UIProvider>
    )
    await waitFor(() => expect(screen.getByText(/Data-Driven Matrix & Synthetic Data Generator/i)).toBeInTheDocument())
    unmount()

    const ciView = render(
      <UIProvider>
        <CIPipelinePage />
      </UIProvider>
    )
    await waitFor(() => expect(screen.getByText(/CI\/CD Pipelines, Webhooks & Flaky Quarantine/i)).toBeInTheDocument())
    ciView.unmount()

    render(
      <UIProvider>
        <QualityGatesPage />
      </UIProvider>
    )
    await waitFor(() => expect(screen.getByText('PASSED')).toBeInTheDocument())
    expect(screen.getByText('4.5h')).toBeInTheDocument()
  })
})
