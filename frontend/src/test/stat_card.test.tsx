import { describe, it, expect } from 'vitest'
import { render, screen } from '@testing-library/react'
import { ShieldCheck } from 'lucide-react'
import { StatCard } from '../components/StatCard'

describe('StatCard Component', () => {
  it('renders label, value, optional delta, and icon', () => {
    render(<StatCard label="Code Coverage" value="91.4%" delta="+3.2% vs last run" icon={ShieldCheck} />)
    expect(screen.getByText('Code Coverage')).toBeInTheDocument()
    expect(screen.getByText('91.4%')).toBeInTheDocument()
    expect(screen.getByText('+3.2% vs last run')).toBeInTheDocument()
  })
})
