import { describe, it, expect, vi } from 'vitest'
import { render, screen, fireEvent, waitFor } from '@testing-library/react'
import { CopyButton } from '../components/CopyButton'

describe('CopyButton Component', () => {
  it('writes text to clipboard and displays Copied feedback', async () => {
    const writeText = vi.fn().mockResolvedValue(undefined)
    Object.assign(navigator, { clipboard: { writeText } })

    render(<CopyButton text="curl http://localhost:8000/health" label="Copy cURL" />)
    fireEvent.click(screen.getByText('Copy cURL'))

    await waitFor(() => expect(writeText).toHaveBeenCalledWith('curl http://localhost:8000/health'))
    expect(screen.getByText('Copied')).toBeInTheDocument()
  })
})
