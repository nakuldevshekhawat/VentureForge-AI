/**
 * ProgressTracker — Real-time SSE-driven agent pipeline visualiser
 * Shows each agent step with animated status indicators.
 */
import React from 'react'
import clsx from 'clsx'
import { CheckCircle2, Circle, XCircle, Loader2 } from 'lucide-react'
import type { AgentProgressStep } from '@/types'

const AGENT_LABELS: Record<string, string> = {
  MarketIntelAgent:    'Market Intelligence',
  BusinessModelAgent:  'Business Model Canvas',
  FinancialModelAgent: 'Financial Model',
  LegalRiskAgent:      'Legal & Risk',
  PitchWriterAgent:    'Pitch Narrative',
}

function StepIcon({ status }: { status: AgentProgressStep['status'] }) {
  if (status === 'complete') return <CheckCircle2 size={18} className="text-green-500 flex-shrink-0" />
  if (status === 'error')    return <XCircle size={18} className="text-red-500 flex-shrink-0" />
  if (status === 'running')  return <Loader2 size={18} className="text-brand-500 animate-spin flex-shrink-0" />
  return <Circle size={18} className="text-border dark:text-slate-600 flex-shrink-0" />
}

interface Props {
  steps: AgentProgressStep[]
  isGenerating: boolean
}

export default function ProgressTracker({ steps, isGenerating }: Props) {
  const completedCount = steps.filter((s) => s.status === 'complete').length
  const pct = steps.length > 0 ? Math.round((completedCount / steps.length) * 100) : 0

  return (
    <div className="bg-white dark:bg-slate-900 border border-border dark:border-slate-700/60 rounded-lg p-5">
      {/* Header */}
      <div className="flex items-center justify-between mb-4">
        <div>
          <p className="text-sm font-semibold text-gray-900 dark:text-slate-100">Blueprint Generation</p>
          <p className="text-xs text-muted dark:text-slate-400 mt-0.5">
            {isGenerating ? `${completedCount}/${steps.length} agents complete` : `${pct}% complete`}
          </p>
        </div>
        <span className={clsx(
          'text-xs font-medium px-2.5 py-1 rounded-full',
          isGenerating
            ? 'bg-brand-100 dark:bg-brand-500/15 text-brand-700 dark:text-brand-400'
            : pct === 100
              ? 'bg-green-100 dark:bg-green-500/15 text-green-700 dark:text-green-400'
              : 'bg-surface dark:bg-slate-800 text-muted dark:text-slate-500'
        )}>
          {isGenerating ? 'Running' : pct === 100 ? 'Complete' : 'Idle'}
        </span>
      </div>

      {/* Progress bar */}
      <div className="w-full h-1.5 bg-surface dark:bg-slate-800 rounded-full overflow-hidden mb-5">
        <div
          className="h-full bg-brand-500 rounded-full transition-all duration-500"
          style={{ width: `${pct}%` }}
        />
      </div>

      {/* Steps */}
      <ol className="space-y-3">
        {steps.map((step) => (
          <li key={step.agent} className="flex items-start gap-3">
            <StepIcon status={step.status} />
            <div className="flex-1 min-w-0">
              <div className="flex items-center justify-between gap-2">
                <span className={clsx(
                  'text-sm font-medium',
                  step.status === 'complete' ? 'text-green-700 dark:text-green-400' :
                  step.status === 'error'    ? 'text-red-600 dark:text-red-400' :
                  step.status === 'running'  ? 'text-gray-900 dark:text-slate-100' : 'text-muted dark:text-slate-500'
                )}>
                  {AGENT_LABELS[step.agent] ?? step.agent}
                </span>
                {step.status === 'running' && (
                  <span className="text-xs text-muted dark:text-slate-500">{step.message}</span>
                )}
              </div>
              {step.status === 'running' && (
                <div className="mt-1 h-0.5 rounded-full shimmer" />
              )}
            </div>
          </li>
        ))}
      </ol>
    </div>
  )
}
