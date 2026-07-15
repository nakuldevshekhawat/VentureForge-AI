/**
 * XAIPanel — Collapsible "Why did AI say this?" explainability panel.
 * Shows reasoning steps, source citations with relevance scores, and assumptions.
 */
import React, { useState } from 'react'
import { ChevronDown, ChevronUp, Info, BookOpen, Brain, AlertTriangle } from 'lucide-react'
import clsx from 'clsx'
import type { XAIMetadata } from '@/types'
import { ConfidenceBadge } from '@/components/ui/Primitives'

interface Props {
  xai: XAIMetadata
  defaultOpen?: boolean
}

export default function XAIPanel({ xai, defaultOpen = false }: Props) {
  const [open, setOpen] = useState(defaultOpen)

  return (
    <div className="border border-border dark:border-slate-700/60 rounded-md overflow-hidden mt-3">
      {/* Toggle button */}
      <button
        onClick={() => setOpen((v) => !v)}
        className="w-full flex items-center justify-between px-4 py-2.5 bg-surface dark:bg-slate-800 hover:bg-gray-50 dark:hover:bg-slate-700 transition-colors text-left"
      >
        <span className="flex items-center gap-2 text-xs font-medium text-muted dark:text-slate-400">
          <Info size={13} />
          Why did AI say this?
        </span>
        <div className="flex items-center gap-2">
          <ConfidenceBadge level={xai.confidence_level} />
          {open ? <ChevronUp size={14} className="text-muted dark:text-slate-500" /> : <ChevronDown size={14} className="text-muted dark:text-slate-500" />}
        </div>
      </button>

      {/* Expandable body */}
      {open && (
        <div className="border-t border-border dark:border-slate-700/60 bg-white dark:bg-slate-900 divide-y divide-border dark:divide-slate-700/60">
          {/* Reasoning steps */}
          <div className="px-4 py-3">
            <p className="flex items-center gap-1.5 text-xs font-semibold text-gray-700 dark:text-slate-300 mb-2">
              <Brain size={12} className="text-brand-500" />
              Reasoning Steps
            </p>
            <ol className="space-y-1">
              {xai.reasoning_steps.map((step, i) => (
                <li key={i} className="flex gap-2 text-xs text-muted dark:text-slate-400">
                  <span className="flex-shrink-0 font-mono text-brand-500">{i + 1}.</span>
                  {step}
                </li>
              ))}
            </ol>
          </div>

          {/* Sources */}
          {xai.sources.length > 0 && (
            <div className="px-4 py-3">
              <p className="flex items-center gap-1.5 text-xs font-semibold text-gray-700 dark:text-slate-300 mb-2">
                <BookOpen size={12} className="text-brand-500" />
                Knowledge Sources ({xai.sources.length})
              </p>
              <ul className="space-y-2">
                {xai.sources.map((src) => (
                  <li key={src.chunk_id} className="text-xs">
                    <div className="flex items-center justify-between">
                      <span className="font-medium text-gray-700 dark:text-slate-300 truncate max-w-xs">{src.document}</span>
                      <span className={clsx(
                        'flex-shrink-0 text-xs px-1.5 py-0.5 rounded font-mono',
                        src.relevance_score > 0.7 ? 'bg-green-100 dark:bg-green-500/15 text-green-700 dark:text-green-400' :
                        src.relevance_score > 0.4 ? 'bg-amber-100 dark:bg-amber-500/15 text-amber-700 dark:text-amber-400' :
                        'bg-red-100 dark:bg-red-500/15 text-red-700 dark:text-red-400'
                      )}>
                        {(src.relevance_score * 100).toFixed(0)}%
                      </span>
                    </div>
                    <p className="text-muted dark:text-slate-500 mt-0.5 line-clamp-2">{src.excerpt}</p>
                  </li>
                ))}
              </ul>
            </div>
          )}

          {/* Assumptions */}
          {xai.assumptions.length > 0 && (
            <div className="px-4 py-3">
              <p className="flex items-center gap-1.5 text-xs font-semibold text-gray-700 dark:text-slate-300 mb-2">
                <AlertTriangle size={12} className="text-amber-500" />
                Assumptions
              </p>
              <ul className="space-y-1">
                {xai.assumptions.map((a, i) => (
                  <li key={i} className="text-xs text-muted dark:text-slate-400 flex gap-1.5">
                    <span className="text-amber-500 flex-shrink-0">·</span>
                    {a}
                  </li>
                ))}
              </ul>
            </div>
          )}

          {/* Disclaimer */}
          <div className="px-4 py-2.5 bg-amber-50 dark:bg-amber-500/10">
            <p className="text-xs text-amber-700 dark:text-amber-400">{xai.disclaimer}</p>
          </div>
        </div>
      )}
    </div>
  )
}
