/** Business Model Canvas section renderer */
import React from 'react'
import { Card, SectionHeading, Badge } from '@/components/ui/Primitives'
import XAIPanel from '@/components/XAIPanel'
import type { AgentOutput } from '@/types'

interface Props { output: AgentOutput }

const BMC_BLOCKS = [
  { key: 'key_partners',         label: 'Key Partners',       color: 'bg-purple-50 dark:bg-purple-950/15 border-purple-200 dark:border-purple-800/30 text-purple-700 dark:text-purple-300' },
  { key: 'key_activities',       label: 'Key Activities',      color: 'bg-blue-50 dark:bg-blue-950/15 border-blue-200 dark:border-blue-800/30 text-blue-700 dark:text-blue-300' },
  { key: 'key_resources',        label: 'Key Resources',       color: 'bg-blue-50 dark:bg-blue-950/15 border-blue-200 dark:border-blue-800/30 text-blue-700 dark:text-blue-300' },
  { key: 'value_propositions',   label: 'Value Propositions',  color: 'bg-green-50 dark:bg-green-950/15 border-green-200 dark:border-green-800/30 text-green-700 dark:text-green-300' },
  { key: 'customer_relationships', label: 'Customer Relations', color: 'bg-amber-50 dark:bg-amber-950/15 border-amber-200 dark:border-amber-800/30 text-amber-700 dark:text-amber-300' },
  { key: 'channels',             label: 'Channels',            color: 'bg-amber-50 dark:bg-amber-950/15 border-amber-200 dark:border-amber-800/30 text-amber-700 dark:text-amber-300' },
  { key: 'customer_segments',    label: 'Customer Segments',   color: 'bg-amber-50 dark:bg-amber-950/15 border-amber-200 dark:border-amber-800/30 text-amber-700 dark:text-amber-300' },
  { key: 'cost_structure',       label: 'Cost Structure',      color: 'bg-red-50 dark:bg-red-950/15 border-red-200 dark:border-red-800/30 text-red-700 dark:text-red-300' },
  { key: 'revenue_streams',      label: 'Revenue Streams',     color: 'bg-green-50 dark:bg-green-950/15 border-green-200 dark:border-green-800/30 text-green-700 dark:text-green-300' },
]

function ListItems({ items }: { items: unknown }) {
  if (Array.isArray(items)) {
    return <ul className="space-y-0.5">{items.map((it, i) => <li key={i} className="text-xs text-gray-700 dark:text-slate-300">• {String(it)}</li>)}</ul>
  }
  if (typeof items === 'object' && items !== null) {
    return <ul className="space-y-0.5">{Object.entries(items as Record<string,unknown>).map(([k,v]) => (
      <li key={k} className="text-xs text-gray-700 dark:text-slate-300"><strong className="text-gray-500 dark:text-slate-400">{k}:</strong> {String(v)}</li>
    ))}</ul>
  }
  return <p className="text-xs text-gray-700 dark:text-slate-300">{String(items)}</p>
}

export default function BusinessModelSection({ output }: Props) {
  const c = output.content as Record<string, unknown>
  const bmc = (c.bmc ?? {}) as Record<string, unknown>
  const pricingTiers = (c.pricing_tiers as Record<string, unknown>[]) ?? []

  return (
    <div className="space-y-5">
      {/* Revenue model pill */}
      {!!c.recommended_revenue_model && (
        <div className="flex items-center gap-3">
          <Badge variant="blue">Recommended Model</Badge>
          <span className="text-sm font-semibold text-gray-900 dark:text-slate-100">{c.recommended_revenue_model as string}</span>
        </div>
      )}

      {/* BMC Grid */}
      <Card>
        <SectionHeading>Business Model Canvas</SectionHeading>
        <div className="grid grid-cols-2 md:grid-cols-3 gap-3">
          {BMC_BLOCKS.map(({ key, label, color }) => (
            bmc[key] ? (
              <div key={key} className={`rounded-md border p-3 ${color}`}>
                <p className="text-xs font-semibold mb-1.5 opacity-90">{label}</p>
                <ListItems items={bmc[key]} />
              </div>
            ) : null
          ))}
        </div>
      </Card>

      {/* Pricing tiers */}
      {pricingTiers.length > 0 && (
        <Card>
          <SectionHeading>Pricing Tiers</SectionHeading>
          <div className="grid gap-3 grid-cols-1 md:grid-cols-3">
            {pricingTiers.map((tier, i) => (
              <div key={i} className={`rounded-lg border p-4 ${i === 1 ? 'border-brand-500 bg-brand-50 dark:bg-brand-500/10' : 'border-border dark:border-slate-700/60 bg-white dark:bg-slate-800'}`}>
                <p className="text-sm font-bold text-gray-900 dark:text-slate-100">{tier.tier_name as string}</p>
                <p className="text-xl font-bold text-brand-600 dark:text-brand-400 my-2">{tier.price as string}</p>
                <p className="text-xs text-muted dark:text-slate-400 mb-3">{tier.target_customer as string}</p>
                <ul className="space-y-1">
                  {(tier.features as string[]).map((f, j) => (
                    <li key={j} className="text-xs text-gray-700 dark:text-slate-300 flex gap-1.5">
                      <span className="text-green-500">✓</span> {f}
                    </li>
                  ))}
                </ul>
              </div>
            ))}
          </div>
        </Card>
      )}

      <XAIPanel xai={output.xai_metadata} />
    </div>
  )
}
