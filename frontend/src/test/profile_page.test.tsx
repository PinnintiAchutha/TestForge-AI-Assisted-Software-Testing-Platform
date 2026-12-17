import { describe, it, expect, vi, beforeEach } from 'vitest'
import { render, screen, waitFor, fireEvent } from '@testing-library/react'
import { UIProvider } from '../context/UIContext'
import { ProfilePage } from '../pages/ProfilePage'

vi.mock('../context/AuthContext', () => ({
  useAuth: () => ({
    user: {
      id: 1,
      email: 'qa@testforge.dev',
      username: 'qa_lead',
      full_name: 'Priya QA',
      job_title: 'Staff QA Engineer',
      is_active: true,
      role: { id: 2, name: 'qa_engineer', display_name: 'QA Engineer', permissions: [] },
    },
    loading: false,
    refreshUser: vi.fn().mockResolvedValue(undefined),
    login: vi.fn(),
    register: vi.fn(),
    logout: vi.fn(),
  }),
}))

describe('ProfilePage', () => {
  beforeEach(() => {
    vi.restoreAllMocks()
  })

  it('displays profile fields, login history, and submits profile updates', async () => {
    const fetchMock = vi.fn().mockImplementation((url: string, opts?: RequestInit) => {
      if (url.includes('/auth/login-activities')) {
        return Promise.resolve({
          ok: true,
          status: 200,
          json: async () => [
            { id: 1, email_attempted: 'qa@testforge.dev', ip_address: '127.0.0.1', success: true, created_at: '2026-12-17T09:00:00Z' },
          ],
        })
      }
      if (url.includes('/auth/me') && opts?.method === 'PATCH') {
        return Promise.resolve({ ok: true, status: 200, json: async () => ({ ok: true }) })
      }
      return Promise.resolve({ ok: true, status: 200, json: async () => [] })
    })
    globalThis.fetch = fetchMock as unknown as typeof fetch

    render(
      <UIProvider>
        <ProfilePage />
      </UIProvider>
    )

    expect(screen.getByDisplayValue('Priya QA')).toBeInTheDocument()
    await waitFor(() => expect(screen.getByText('qa@testforge.dev')).toBeInTheDocument())

    fireEvent.click(screen.getByRole('button', { name: /Save Profile/i }))
    await waitFor(() => {
      expect(fetchMock).toHaveBeenCalledWith(expect.stringContaining('/auth/me'), expect.objectContaining({ method: 'PATCH' }))
    })
  })
})
