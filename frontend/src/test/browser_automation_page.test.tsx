import { describe, it, expect, vi, beforeEach } from 'vitest'
import { render, screen, waitFor, fireEvent } from '@testing-library/react'
import { UIProvider } from '../context/UIContext'
import { BrowserAutomationPage } from '../pages/BrowserAutomationPage'

describe('BrowserAutomationPage Component', () => {
  beforeEach(() => {
    vi.restoreAllMocks()
  })

  it('displays runtime capabilities and switches to POM generator tab', async () => {
    globalThis.fetch = vi.fn().mockImplementation((url: string) => {
      if (url.includes('/browser/capabilities')) {
        return Promise.resolve({ ok: true, status: 200, json: async () => ({ selenium_installed: false, playwright_installed: false, pillow_installed: true, recommended_mode: 'dom_probe', notes: {} }) })
      }
      if (url.includes('/projects')) {
        return Promise.resolve({ ok: true, status: 200, json: async () => [{ id: 1, key: 'FIN', name: 'FinCore', status: 'active', config: {}, owner_id: 1, created_at: '', updated_at: '', member_count: 1, test_case_count: 1, open_bug_count: 0, pass_rate: 100 }] })
      }
      return Promise.resolve({ ok: true, status: 200, json: async () => [] })
    }) as unknown as typeof fetch

    render(
      <UIProvider>
        <BrowserAutomationPage />
      </UIProvider>
    )

    await waitFor(() => expect(screen.getByText(/Recommended Mode: dom_probe/i)).toBeInTheDocument())
    fireEvent.click(screen.getByRole('button', { name: /Page Object Model Generator/i }))
    expect(screen.getByRole('button', { name: /Generate Page Object Class/i })).toBeInTheDocument()
  })
})
