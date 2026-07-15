import { describe, it, expect } from 'vitest'
import { render, screen } from '@testing-library/react'
import { MemoryRouter } from 'react-router-dom'
import React from 'react'

// ── Primitives ─────────────────────────────────────────────────────────────────
import { Badge, ConfidenceBadge, ProgressBar } from '@/components/ui/Primitives'

describe('Badge', () => {
  it('renders children', () => {
    render(<Badge>hello</Badge>)
    expect(screen.getByText('hello')).toBeInTheDocument()
  })
  it('applies green variant for high confidence', () => {
    render(<ConfidenceBadge level="high" />)
    expect(screen.getByText('HIGH confidence')).toBeInTheDocument()
  })
})

describe('ProgressBar', () => {
  it('renders without crashing', () => {
    const { container } = render(<ProgressBar value={50} />)
    expect(container.querySelector('.bg-brand-500')).toBeTruthy()
  })
})

// ── MarketSizeChart ────────────────────────────────────────────────────────────
import MarketSizeChart from '@/components/charts/MarketSizeChart'

describe('MarketSizeChart', () => {
  it('renders without crashing with valid values', () => {
    render(<MarketSizeChart tam="$6B" sam="$1.2B" som="$12M" />)
    // Recharts renders SVG; just check no throw
    expect(document.querySelector('svg')).toBeTruthy()
  })

  it('shows fallback when all values are zero', () => {
    render(<MarketSizeChart tam="N/A" sam="N/A" som="N/A" />)
    expect(screen.getByText(/not available/i)).toBeInTheDocument()
  })
})

// ── XAIPanel ───────────────────────────────────────────────────────────────────
import XAIPanel from '@/components/XAIPanel'
import type { XAIMetadata } from '@/types'

const mockXAI: XAIMetadata = {
  agent: 'MarketIntelAgent',
  model: 'ibm/granite-13b-chat-v2',
  reasoning_steps: ['Retrieved 5 market chunks', 'Applied TAM framework'],
  sources: [
    {
      chunk_id: 'c1',
      document: 'India SaaS 2024',
      corpus_type: 'market_reports',
      relevance_score: 0.89,
      excerpt: 'India SaaS market...',
    },
  ],
  assumptions: ['18% CAGR assumed'],
  confidence_level: 'high',
  disclaimer: 'AI-generated content.',
}

describe('XAIPanel', () => {
  it('renders toggle button', () => {
    render(<XAIPanel xai={mockXAI} />)
    expect(screen.getByText(/why did ai say this/i)).toBeInTheDocument()
  })

  it('shows content when defaultOpen=true', () => {
    render(<XAIPanel xai={mockXAI} defaultOpen={true} />)
    expect(screen.getByText('Retrieved 5 market chunks')).toBeInTheDocument()
    expect(screen.getByText('18% CAGR assumed')).toBeInTheDocument()
  })

  it('shows source citation with relevance score', () => {
    render(<XAIPanel xai={mockXAI} defaultOpen={true} />)
    expect(screen.getByText('India SaaS 2024')).toBeInTheDocument()
    expect(screen.getByText('89%')).toBeInTheDocument()
  })
})

// ── ProgressTracker ────────────────────────────────────────────────────────────
import ProgressTracker from '@/components/ProgressTracker'
import type { AgentProgressStep } from '@/types'

const mockSteps: AgentProgressStep[] = [
  { agent: 'MarketIntelAgent',    status: 'complete', section: 'market_intel' },
  { agent: 'BusinessModelAgent',  status: 'running',  section: 'business_model', message: 'Designing...' },
  { agent: 'FinancialModelAgent', status: 'pending',  section: 'financial_model' },
]

describe('ProgressTracker', () => {
  it('renders all steps', () => {
    render(<ProgressTracker steps={mockSteps} isGenerating={true} />)
    expect(screen.getByText('Market Intelligence')).toBeInTheDocument()
    expect(screen.getByText('Business Model Canvas')).toBeInTheDocument()
  })

  it('shows Designing message for running step', () => {
    render(<ProgressTracker steps={mockSteps} isGenerating={true} />)
    expect(screen.getByText('Designing...')).toBeInTheDocument()
  })
})
