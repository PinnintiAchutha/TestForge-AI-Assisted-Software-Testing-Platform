import { describe, it, expect } from 'vitest'
import { render, screen } from '@testing-library/react'
import { MemoryRouter } from 'react-router-dom'
import { UIProvider } from '../context/UIContext'
import { AuthProvider } from '../context/AuthContext'
import { LoginPage } from '../pages/LoginPage'
import { Badge } from '../components/Badge'

describe('TestForge Frontend Components', () => {
  it('renders LoginPage with TestForge branding and demo quick sign-in', () => {
    render(
      <MemoryRouter>
        <UIProvider>
          <AuthProvider>
            <LoginPage />
          </AuthProvider>
        </UIProvider>
      </MemoryRouter>
    )
    expect(screen.getByText(/TestForge Enterprise/i)).toBeInTheDocument()
    expect(screen.getByText(/Sign In to TestForge/i)).toBeInTheDocument()
    expect(screen.getByText(/QA Engineer/i)).toBeInTheDocument()
  })

  it('renders Badge formatting underscores into readable labels', () => {
    render(<Badge label="in_progress" />)
    expect(screen.getByText('in progress')).toBeInTheDocument()
  })
})
