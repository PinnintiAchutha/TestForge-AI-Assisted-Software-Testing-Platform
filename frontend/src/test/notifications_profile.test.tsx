import { describe, it, expect, vi, beforeEach } from 'vitest'
import { render, screen, waitFor } from '@testing-library/react'
import { UIProvider } from '../context/UIContext'
import { NotificationsPage } from '../pages/NotificationsPage'

describe('NotificationsPage Component', () => {
  beforeEach(() => {
    vi.restoreAllMocks()
  })

  it('displays notification alerts and preference toggles', async () => {
    globalThis.fetch = vi.fn().mockImplementation((url: string) => {
      if (url.includes('/notifications/preferences')) {
        return Promise.resolve({ ok: true, status: 200, json: async () => ({ on_execution_complete: true, on_test_failure: true, on_bug_assigned: true, on_project_activity: false }) })
      }
      if (url.includes('/notifications')) {
        return Promise.resolve({ ok: true, status: 200, json: async () => [{ id: 1, category: 'test_failure', title: 'Smoke Run Failed', message: '1 test failed', is_read: false, created_at: '2026-12-17T08:00:00Z' }] })
      }
      return Promise.resolve({ ok: true, status: 200, json: async () => [] })
    }) as unknown as typeof fetch

    render(
      <UIProvider>
        <NotificationsPage />
      </UIProvider>
    )

    await waitFor(() => expect(screen.getByText('Smoke Run Failed')).toBeInTheDocument())
    expect(screen.getByText('Test Execution Completion')).toBeInTheDocument()
  })
})
