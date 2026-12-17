import { describe, it, expect, vi } from 'vitest'
import { render, screen, fireEvent } from '@testing-library/react'
import { SearchInput } from '../components/SearchInput'

describe('SearchInput Component', () => {
  it('updates on input and clears when clear button clicked', () => {
    const onChange = vi.fn()
    render(<SearchInput value="jwt" onChange={onChange} placeholder="Filter cases..." />)
    const input = screen.getByPlaceholderText('Filter cases...')
    fireEvent.change(input, { target: { value: 'oauth' } })
    expect(onChange).toHaveBeenCalledWith('oauth')

    fireEvent.click(screen.getByLabelText('Clear search'))
    expect(onChange).toHaveBeenCalledWith('')
  })
})
