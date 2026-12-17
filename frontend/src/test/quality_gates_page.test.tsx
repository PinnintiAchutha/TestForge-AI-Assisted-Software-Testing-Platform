import { describe, it, expect, vi, beforeEach } from 'vitest'
import { render, screen, waitFor } from '@testing-library/react'
import { QualityGatesPage } from '../pages/QualityGatesPage'

describe('QualityGatesPage', () => {
  beforeEach(() => {
    vi.restoreAllMocks()
  })

  it('renders gate verdict, SLA compliance metrics, and breached defects', async () => {
    globalThis.fetch = vi.fn().mockImplementation((url: string) => {
      if (url.includes('/projects')) {
        return Promise.resolve({
          ok: true,
          status: 200,
          json: async () => [{ id: 1, name: 'Wallet Service', key: 'WAL', status: 'active' }],
        })
      }
      if (url.includes('/quality-gates/evaluate/')) {
        return Promise.resolve({
          ok: true,
          status: 200,
          json: async () => ({
            verdict: 'PASSED',
            passed_rules: 4,
            total_rules: 4,
            checks: [{ rule: 'pass_rate', label: 'Min Pass Rate', actual: 97.5, threshold: '>= 90%', passed: true }],
          }),
        })
      }
      if (url.includes('/quality-gates/bug-sla/')) {
        return Promise.resolve({
          ok: true,
          status: 200,
          json: async () => ({
            total_bugs: 3,
            open_bugs: 1,
            resolved_bugs: 2,
            mttr_hours: 4.5,
            sla_breached_count: 1,
            sla_at_risk_count: 0,
            breached_bugs: [{ bug_key: 'WAL-12', title: 'Race on refund', severity: 'critical', age_hours: 9, sla_hours: 4 }],
            aging_buckets: { '<24h': 1, '1-3d': 0 },
          }),
        })
      }
      return Promise.resolve({ ok: true, status: 200, json: async () => [] })
    }) as unknown as typeof fetch

    render(<QualityGatesPage />)

    await waitFor(() => expect(screen.getByText('PASSED')).toBeInTheDocument())
    expect(screen.getByText('Min Pass Rate')).toBeInTheDocument()
    expect(screen.getByText('4.5h')).toBeInTheDocument()
    expect(screen.getByText('WAL-12')).toBeInTheDocument()
  })
})
