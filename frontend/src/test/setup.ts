import '@testing-library/jest-dom'

// Mock ResizeObserver for Recharts components inside jsdom
class ResizeObserverMock {
  observe() {}
  unobserve() {}
  disconnect() {}
}

globalThis.ResizeObserver = ResizeObserverMock
