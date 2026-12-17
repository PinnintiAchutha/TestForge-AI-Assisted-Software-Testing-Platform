import { describe, it, expect, vi, beforeEach } from 'vitest'
import { render, screen, waitFor, fireEvent } from '@testing-library/react'
import { UIProvider } from '../context/UIContext'
import { APITestingPage } from '../pages/APITestingPage'

describe('APITestingPage Component', () => {
  beforeEach(() => {
    vi.restoreAllMocks()
  })

  it('displays API collections, requests, and opens Contract Drift modal', async () => {
    globalThis.fetch = vi.fn().mockImplementation((url: string) => {
      if (url.includes('/projects')) {
        return Promise.resolve({ ok: true, status: 200, json: async () => [{ id: 1, key: 'FIN', name: 'FinCore', status: 'active', config: {}, owner_id: 1, created_at: '', updated_at: '', member_count: 1, test_case_count: 1, open_bug_count: 0, pass_rate: 100 }] })
      }
      if (url.includes('/api-testing/collections')) {
        return Promise.resolve({ ok: true, status: 200, json: async () => [{ id: 1, project_id: 1, name: 'Health Suite', base_url: 'http://127.0.0.1:8000', default_headers: {}, request_count: 1 }] })
      }
      if (url.includes('/api-testing/requests')) {
        return Promise.resolve({ ok: true, status: 200, json: async () => [{ id: 1, collection_id: 1, name: 'Health Endpoint', method: 'GET', url: '/api/v1/health', headers: {}, query_params: {}, expected_status: 200, max_response_time_ms: 500 }] })
      }
      return Promise.resolve({ ok: true, status: 200, json: async () => [] })
    }) as unknown as typeof fetch

    render(
      <UIProvider>
        <APITestingPage />
      </UIProvider>
    )

    await waitFor(() => expect(screen.getByText('Health Endpoint')).toBeInTheDocument())
    fireEvent.click(screen.getByRole('button', { name: /Contract Drift/i }))
    expect(screen.getByText(/API Contract Drift Detector/i)).toBeInTheDocument()
  })
})
