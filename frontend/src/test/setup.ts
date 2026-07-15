import '@testing-library/jest-dom'
import React from 'react'
import { vi } from 'vitest'

class ResizeObserver {
  observe() {}
  unobserve() {}
  disconnect() {}
}

window.ResizeObserver = ResizeObserver;

vi.mock('recharts', async (importOriginal) => {
  const original = await importOriginal<typeof import('recharts')>()
  return {
    ...original,
    ResponsiveContainer: ({ children, width, height }: any) => {
      const mockWidth = typeof width === 'string' && width.endsWith('%') ? 500 : width || 500;
      const mockHeight = typeof height === 'string' && height.endsWith('%') ? 300 : height || 300;
      return React.createElement(
        'div',
        { style: { width: mockWidth, height: mockHeight } },
        React.isValidElement(children)
          ? React.cloneElement(children as React.ReactElement<any>, { width: mockWidth, height: mockHeight })
          : children
      );
    }
  }
})

