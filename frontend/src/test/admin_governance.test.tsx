import { describe, it, expect, vi, beforeEach } from 'vitest'
import { render, screen, waitFor, fireEvent } from '@testing-library/react'
import { UIProvider } from '../context/UIContext'
import { GovernancePage } from '../pages/GovernancePage'

describe('GovernancePage Component', () => {
  beforeEach(() => {
    vi.restoreAllMocks()
  })

  it('renders RBAC matrix and switches to Security Events tab', async () => {
    globalThis.fetch = vi.fn().mockImplementation((url: string) => {
      if (url.includes('/governance/roles')) {
        return Promise.resolve({
          ok: true,
          status: 200,
          json: async () => [
            { id: 1, name: 'admin', display_name: 'Administrator', permissions: [{ id: 1, code: 'admin:manage', name: 'Admin', module: 'admin' }] },
          ],
        })
      }
      if (url.includes('/governance/permissions')) {
        return Promise.resolve({ ok: true, status: 200, json: async () => [{ id: 1, code: 'admin:manage', name: 'Admin', module: 'admin' }] })
      }
      if (url.includes('/governance/security-events')) {
        return Promise.resolve({ ok: true, status: 200, json: async () => [{ id: 1, event_type: 'role_created', severity: 'warning', summary: 'Created security_auditor', created_at: '2026-12-17T08:00:00Z' }] })
      }
      return Promise.resolve({ ok: true, status: 200, json: async () => [] })
    }) as unknown as typeof fetch

    render(
      <UIProvider>
        <GovernancePage />
      </UIProvider>
    )

    await waitFor(() => expect(screen.getByText('Live Permission Matrix')).toBeInTheDocument())
    fireEvent.click(screen.getByRole('button', { name: /Security Events/i }))
    expect(screen.getByText('Created security_auditor')).toBeInTheDocument()
  })
})
