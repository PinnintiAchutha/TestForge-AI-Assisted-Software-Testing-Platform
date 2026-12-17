import { describe, it, expect, vi, beforeEach } from 'vitest'
import { render, screen, waitFor, fireEvent } from '@testing-library/react'
import { UIProvider } from '../context/UIContext'
import { ProjectsPage } from '../pages/ProjectsPage'

describe('ProjectsPage Component', () => {
  beforeEach(() => {
    vi.restoreAllMocks()
  })

  it('lists projects and opens New Project modal', async () => {
    const fetchMock = vi.fn().mockImplementation((url: string) => {
      if (url.includes('/projects')) {
        return Promise.resolve({
          ok: true,
          status: 200,
          json: async () => [
            {
              id: 1,
              name: 'FinCore Payment',
              key: 'FIN',
              description: 'Payment microservice',
              status: 'active',
              config: {},
              owner_id: 1,
              created_at: '',
              updated_at: '',
              member_count: 4,
              test_case_count: 10,
              open_bug_count: 1,
              pass_rate: 92,
            },
          ],
        })
      }
      return Promise.resolve({ ok: true, status: 200, json: async () => [] })
    })
    globalThis.fetch = fetchMock as unknown as typeof fetch

    render(
      <UIProvider>
        <ProjectsPage />
      </UIProvider>
    )

    await waitFor(() => expect(screen.getByText('FinCore Payment')).toBeInTheDocument())
    expect(screen.getByText('92%')).toBeInTheDocument()

    fireEvent.click(screen.getByRole('button', { name: /New Project/i }))
    expect(screen.getByText(/Create Testing Project/i)).toBeInTheDocument()
  })
})
