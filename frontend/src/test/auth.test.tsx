import { describe, it, expect, vi, beforeEach } from 'vitest'
import { render, screen, fireEvent, waitFor } from '@testing-library/react'
import { MemoryRouter } from 'react-router-dom'
import { UIProvider } from '../context/UIContext'
import { AuthProvider } from '../context/AuthContext'
import { LoginPage } from '../pages/LoginPage'

const renderLogin = () =>
  render(
    <MemoryRouter>
      <UIProvider>
        <AuthProvider>
          <LoginPage />
        </AuthProvider>
      </UIProvider>
    </MemoryRouter>
  )

describe('Authentication & LoginPage Flows', () => {
  beforeEach(() => {
    localStorage.clear()
    vi.restoreAllMocks()
  })

  it('switches between login, register, and password reset tabs', () => {
    renderLogin()
    expect(screen.getByText(/Sign In to TestForge/i)).toBeInTheDocument()

    fireEvent.click(screen.getByRole('button', { name: /register/i }))
    expect(screen.getByText(/Create Account/i)).toBeInTheDocument()
    expect(screen.getByText(/Full Name/i)).toBeInTheDocument()

    fireEvent.click(screen.getByRole('button', { name: /Reset Password/i }))
    expect(screen.getByText(/Request Reset Token/i)).toBeInTheDocument()
  })

  it('populates credentials when clicking quick demo role buttons and submits login', async () => {
    const fetchMock = vi.fn().mockResolvedValue({
      ok: true,
      status: 200,
      json: async () => ({
        access_token: 'tok-123',
        refresh_token: 'ref-456',
        user: {
          id: 2,
          email: 'qa@testforge.io',
          username: 'qa_lead',
          full_name: 'Marcus Chen',
          avatar_color: '#10b981',
          is_active: true,
          role: { id: 2, name: 'qa_engineer', display_name: 'QA Engineer', permissions: [] },
          created_at: '2026-01-01T00:00:00Z',
        },
      }),
    })
    globalThis.fetch = fetchMock as unknown as typeof fetch

    renderLogin()
    fireEvent.click(screen.getByText(/qa@testforge.io/i))
    fireEvent.click(screen.getByRole('button', { name: /Sign In to TestForge/i }))

    await waitFor(() => {
      expect(fetchMock).toHaveBeenCalledWith(
        '/api/v1/auth/login',
        expect.objectContaining({ method: 'POST' })
      )
    })
  })
})
