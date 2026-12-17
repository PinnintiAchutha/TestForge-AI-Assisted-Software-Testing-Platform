import { describe, it, expect, vi, beforeEach } from 'vitest'
import { render, screen, waitFor, fireEvent } from '@testing-library/react'
import { UIProvider } from '../context/UIContext'
import { AdminPage } from '../pages/AdminPage'

describe('AdminPage', () => {
  beforeEach(() => {
    vi.restoreAllMocks()
  })

  it('loads users, audit logs, and toggles tabs cleanly', async () => {
    globalThis.fetch = vi.fn().mockImplementation((url: string) => {
      if (url.includes('/admin/users')) {
        return Promise.resolve({
          ok: true,
          status: 200,
          json: async () => [
            {
              id: 1,
              email: 'admin@testforge.dev',
              username: 'admin',
              full_name: 'Alice Admin',
              is_active: true,
              role: { id: 1, name: 'admin', display_name: 'Administrator', permissions: [] },
            },
          ],
        })
      }
      if (url.includes('/admin/audit-logs')) {
        return Promise.resolve({
          ok: true,
          status: 200,
          json: async () => [
            { id: 11, username: 'admin', action: 'USER_UPDATED', resource_type: 'user', resource_id: '2', created_at: '2026-12-17T08:00:00Z' },
          ],
        })
      }
      if (url.includes('/admin/configs')) {
        return Promise.resolve({
          ok: true,
          status: 200,
          json: async () => [{ id: 1, key: 'EXECUTION_TIMEOUT_SECONDS', value: '60', description: 'Run limit' }],
        })
      }
      if (url.includes('/admin/health')) {
        return Promise.resolve({
          ok: true,
          status: 200,
          json: async () => ({
            status: 'healthy',
            database: { engine: 'sqlite', status: 'connected', latency_ms: 1.2 },
            system: { os: 'Linux', python_version: '3.12', cpu_percent: 12, memory_used_percent: 45 },
            celery_enabled: false,
          }),
        })
      }
      return Promise.resolve({ ok: true, status: 200, json: async () => ({ total_users: 5 }) })
    }) as unknown as typeof fetch

    render(
      <UIProvider>
        <AdminPage />
      </UIProvider>
    )

    await waitFor(() => expect(screen.getByText('Alice Admin')).toBeInTheDocument())
    fireEvent.click(screen.getByRole('button', { name: /Audit Logs/i }))
    await waitFor(() => expect(screen.getByText('USER_UPDATED')).toBeInTheDocument())

    fireEvent.click(screen.getByRole('button', { name: /System Config/i }))
    expect(screen.getByText('EXECUTION_TIMEOUT_SECONDS')).toBeInTheDocument()
  })
})
