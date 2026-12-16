import { describe, it, expect, vi } from 'vitest'
import { render, screen, fireEvent } from '@testing-library/react'
import { FlaskConical } from 'lucide-react'
import { Badge } from '../components/Badge'
import { Modal } from '../components/Modal'
import { EmptyState, LoadingState } from '../components/States'

describe('Shared UI Components', () => {
  it('renders Badge variants cleanly', () => {
    render(
      <div>
        <Badge label="passed" />
        <Badge label="in_progress" />
        <Badge label="critical" />
      </div>
    )
    expect(screen.getByText('passed')).toBeInTheDocument()
    expect(screen.getByText('in progress')).toBeInTheDocument()
    expect(screen.getByText('critical')).toBeInTheDocument()
  })

  it('opens and closes Modal dialog via close button', () => {
    const onClose = vi.fn()
    const { rerender } = render(
      <Modal open={false} title="Hidden Modal" onClose={onClose}>
        <div>Body</div>
      </Modal>
    )
    expect(screen.queryByText('Hidden Modal')).not.toBeInTheDocument()

    rerender(
      <Modal open={true} title="Active Modal" onClose={onClose}>
        <div>Modal Body Content</div>
      </Modal>
    )
    expect(screen.getByText('Active Modal')).toBeInTheDocument()
    expect(screen.getByText('Modal Body Content')).toBeInTheDocument()

    fireEvent.click(screen.getByRole('button'))
    expect(onClose).toHaveBeenCalledTimes(1)
  })

  it('renders LoadingState and EmptyState with action button', () => {
    const onAction = vi.fn()
    render(
      <div>
        <LoadingState text="Fetching runs..." />
        <EmptyState
          icon={FlaskConical}
          title="No Datasets"
          description="Create a dataset to begin."
          action={<button onClick={onAction}>Create Now</button>}
        />
      </div>
    )
    expect(screen.getByText('Fetching runs...')).toBeInTheDocument()
    expect(screen.getByText('No Datasets')).toBeInTheDocument()
    fireEvent.click(screen.getByText('Create Now'))
    expect(onAction).toHaveBeenCalled()
  })
})
