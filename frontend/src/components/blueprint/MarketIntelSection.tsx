/** Market Intelligence section renderer */
import React from 'react'
import { TrendingUp, Users, Target, BarChart3 } from 'lucide-react'
import { Card, SectionHeading, Badge, ConfidenceBadge } from '@/components/ui/Primitives'
import XAIPanel from '@/components/XAIPanel'
import MarketSizeChart from '@/components/charts/MarketSizeChart'
import type { AgentOutput } from '@/types'

interface Props { output: AgentOutput }

export default function MarketIntelSection({ output }: Props) {
  const c = output.content as Record<string, unknown>
  const tam = (c.tam_estimate as Record<string, string> | undefined)?.value ?? 'N/A'
  const sam = (c.sam_estimate as Record<string, string> | undefined)?.value ?? 'N/A'
  const som = (c.som_estimate as Record<string, string> | undefined)?.value ?? 'N/A'
  const competitors = (c.competitor_matrix as unknown[]) ?? []
  const trends = (c.market_trends as string[]) ?? []
  const persona = c.customer_persona as Record<string, unknown> | undefined
  const growth = c.market_growth_rate as string | undefined

  return (
    <div className="space-y-5">
      {/* Market sizing */}
      <Card>
        <SectionHeading>Market Sizing</SectionHeading>
        {growth && <p className="text-xs text-brand-600 font-medium mb-4">Growth Rate: {growth}</p>}
        <MarketSizeChart tam={tam} sam={sam} som={som} />
        <div className="grid grid-cols-3 gap-3 mt-4">
          {[{label:'TAM',val:tam},{label:'SAM',val:sam},{label:'SOM',val:som}].map(({label,val})=>(
            <div key={label} className="text-center p-3 bg-surface dark:bg-slate-800 rounded-lg">
              <p className="text-xs text-muted dark:text-slate-400">{label}</p>
              <p className="text-base font-bold text-gray-900 dark:text-slate-100 mt-0.5">{val}</p>
            </div>
          ))}
        </div>
      </Card>

      {/* Competitor matrix */}
      {competitors.length > 0 && (
        <Card>
          <SectionHeading>Competitor Landscape</SectionHeading>
          <div className="space-y-3">
            {(competitors as Record<string, unknown>[]).map((comp, i) => (
              <div key={i} className="border border-border dark:border-slate-700/60 rounded-md p-3">
                <div className="flex items-center justify-between mb-1.5">
                  <span className="text-sm font-semibold text-gray-900 dark:text-slate-100">{comp.name as string}</span>
                  <Badge variant={comp.market_position === 'leader' ? 'blue' : 'gray'}>
                    {comp.market_position as string}
                  </Badge>
                </div>
                <p className="text-xs text-muted dark:text-slate-400 mb-2">{comp.description as string}</p>
                <div className="grid grid-cols-2 gap-2 text-xs">
                  <div>
                    <p className="font-medium text-green-700 dark:text-green-400 mb-0.5">Strengths</p>
                    {(comp.strengths as string[]).map((s, j) => <p key={j} className="text-muted dark:text-slate-400">+ {s}</p>)}
                  </div>
                  <div>
                    <p className="font-medium text-red-600 dark:text-red-400 mb-0.5">Weaknesses</p>
                    {(comp.weaknesses as string[]).map((w, j) => <p key={j} className="text-muted dark:text-slate-400">− {w}</p>)}
                  </div>
                </div>
              </div>
            ))}
          </div>
        </Card>
      )}

      {/* Market trends */}
      {trends.length > 0 && (
        <Card>
          <SectionHeading>Market Trends</SectionHeading>
          <ul className="space-y-2">
            {trends.map((t, i) => (
              <li key={i} className="flex gap-2 text-sm text-gray-700 dark:text-slate-300">
                <TrendingUp size={14} className="text-brand-500 flex-shrink-0 mt-0.5" />
                {t}
              </li>
            ))}
          </ul>
        </Card>
      )}

      {/* Customer persona */}
      {!!persona && (
        <Card>
          <SectionHeading>Customer Persona</SectionHeading>
          <div className="flex items-start gap-4">
            <div className="w-12 h-12 rounded-full bg-brand-100 dark:bg-brand-500/15 flex items-center justify-center text-brand-600 dark:text-brand-400 font-bold text-lg">
              {(persona.name as string)?.[0] ?? 'P'}
            </div>
            <div className="flex-1 space-y-1.5 text-sm">
              <p className="font-semibold text-gray-900 dark:text-slate-100">{persona.name as string}</p>
              <p className="text-muted dark:text-slate-400 text-xs">{persona.role as string} · {persona.demographics as string}</p>
              {(persona.pain_points as string[])?.map((pp, i) => (
                <p key={i} className="text-xs text-gray-700 dark:text-slate-300">⚡ {pp}</p>
              ))}
              {!!persona.jobs_to_be_done && (
                <p className="text-xs bg-brand-50 dark:bg-brand-500/10 px-3 py-1.5 rounded border-l-2 border-brand-500 dark:text-slate-300">
                  <strong>JTBD:</strong> {persona.jobs_to_be_done as string}
                </p>
              )}
            </div>
          </div>
        </Card>
      )}

      <XAIPanel xai={output.xai_metadata} />
    </div>
  )
}
