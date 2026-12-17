import { describe, it, expect } from 'vitest'
import { render, screen } from '@testing-library/react'
import { SeverityPill } from '../components/SeverityPill'

describe('SeverityPill', () => {
  it('renders severity levels with appropriate styling', () => {
    const { rerender } = render(<SeverityPill severity="critical" />)
    const pill = screen.getByTestId('severity-pill')
    expect(pill).toHaveTextContent('critical')
    expect(pill.className).toContain('text-rose-600')

    rerender(<SeverityPill severity="low" compact />)
    expect(screen.getByTestId('severity-pill')).toHaveTextContent('low')
    expect(screen.getByTestId('severity-pill').className).toContain('text-[10px]')
  })
})
