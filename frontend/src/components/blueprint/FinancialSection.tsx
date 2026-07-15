/** Financial Model section renderer */
import React from 'react'
import { Card, SectionHeading } from '@/components/ui/Primitives'
import XAIPanel from '@/components/XAIPanel'
import RevenueChart from '@/components/charts/RevenueChart'
import type { AgentOutput } from '@/types'

interface Props { output: AgentOutput }

export default function FinancialSection({ output }: Props) {
  const c = output.content as Record<string, unknown>
  const assumptions = c.assumptions as Record<string, string> | undefined
  const projections = (c.projections_3yr as Record<string, unknown>[]) ?? []
  const breakEven = c.break_even_analysis as Record<string, string> | undefined
  const funding = c.funding_recommendation as Record<string, unknown> | undefined

  return (
    <div className="space-y-5">
      {/* Revenue projection chart */}
      {projections.length > 0 && (
        <Card>
          <SectionHeading>3-Year Revenue Projection</SectionHeading>
          <RevenueChart projections={projections} />
          <div className="mt-4 overflow-x-auto">
            <table className="w-full text-xs">
              <thead>
               <tr className="bg-surface dark:bg-slate-800">
                  {['Year','Revenue','Costs','Gross Profit','EBITDA','Customers'].map(h => (
                    <th key={h} className="text-left px-3 py-2 font-semibold text-muted dark:text-slate-400 border border-border dark:border-slate-700/60">{h}</th>
                  ))}
                </tr>
              </thead>
              <tbody>
                {projections.map((p, i) => (
                  <tr key={i} className={i % 2 === 0 ? 'bg-white dark:bg-slate-900' : 'bg-surface dark:bg-slate-800'}>
                    <td className="px-3 py-2 border border-border dark:border-slate-700/60 font-medium dark:text-slate-200">Year {p.year as number}</td>
                    <td className="px-3 py-2 border border-border dark:border-slate-700/60 text-green-700 dark:text-green-400">{p.annual_revenue as string}</td>
                    <td className="px-3 py-2 border border-border dark:border-slate-700/60 text-red-600 dark:text-red-400">{p.annual_costs as string}</td>
                    <td className="px-3 py-2 border border-border dark:border-slate-700/60 dark:text-slate-300">{p.gross_profit as string}</td>
                    <td className="px-3 py-2 border border-border dark:border-slate-700/60 dark:text-slate-300">{p.ebitda as string}</td>
                    <td className="px-3 py-2 border border-border dark:border-slate-700/60 dark:text-slate-300">{p.customers_end_of_year as string}</td>
                  </tr>
                ))}
              </tbody>
            </table>
          </div>
        </Card>
      )}

      {/* Unit economics */}
      {assumptions && (
        <Card>
          <SectionHeading>Unit Economics</SectionHeading>
          <div className="grid grid-cols-2 md:grid-cols-3 gap-3">
            {[
              {label:'CAC',val:assumptions.cac},
              {label:'LTV',val:assumptions.ltv},
              {label:'LTV:CAC',val:assumptions.ltv_cac_ratio},
              {label:'Gross Margin',val:assumptions.gross_margin_percent},
              {label:'Monthly Churn',val:assumptions.monthly_churn_rate},
              {label:'CAC Payback',val:assumptions.cac_payback_months ? `${assumptions.cac_payback_months} mo` : undefined},
            ].filter(x => x.val).map(({label,val}) => (
              <div key={label} className="bg-surface dark:bg-slate-800 rounded-lg p-3 text-center">
                <p className="text-xs text-muted dark:text-slate-400">{label}</p>
                <p className="text-sm font-bold text-gray-900 dark:text-slate-100 mt-0.5">{val}</p>
              </div>
            ))}
          </div>
        </Card>
      )}

      {/* Break-even */}
      {breakEven && (
        <Card>
          <SectionHeading>Break-Even Analysis</SectionHeading>
          <div className="grid grid-cols-3 gap-3 text-center">
            <div className="bg-surface dark:bg-slate-800 rounded-lg p-3">
              <p className="text-xs text-muted dark:text-slate-400">Break-Even Month</p>
              <p className="text-sm font-bold text-gray-900 dark:text-slate-100">{breakEven.break_even_month}</p>
            </div>
            <div className="bg-surface dark:bg-slate-800 rounded-lg p-3">
              <p className="text-xs text-muted dark:text-slate-400">MRR Required</p>
              <p className="text-sm font-bold text-gray-900 dark:text-slate-100">{breakEven.break_even_mrr ?? '—'}</p>
            </div>
            <div className="bg-surface dark:bg-slate-800 rounded-lg p-3">
              <p className="text-xs text-muted dark:text-slate-400">Customers Needed</p>
              <p className="text-sm font-bold text-gray-900 dark:text-slate-100">{breakEven.break_even_customers ?? '—'}</p>
            </div>
          </div>
        </Card>
      )}

      {/* Funding recommendation */}
      {funding && (
        <Card>
          <SectionHeading>Funding Recommendation</SectionHeading>
          <div className="flex items-start gap-4 mb-4">
            <div className="text-center">
              <p className="text-2xl font-bold text-brand-600 dark:text-brand-400">{funding.amount as string}</p>
              <p className="text-xs text-muted dark:text-slate-400">{funding.type as string}</p>
            </div>
            <div>
              <p className="text-sm text-gray-700 dark:text-slate-300"><strong>Runway:</strong> {funding.runway_months as string} months</p>
              {(funding.key_milestones_with_funding as string[])?.map((m, i) => (
                <p key={i} className="text-xs text-muted dark:text-slate-400 mt-1">✓ {m}</p>
              ))}
            </div>
          </div>
          {!!funding.use_of_funds && (
            <div>
              <p className="text-xs font-semibold text-gray-700 dark:text-slate-300 mb-2">Use of Funds</p>
              {Object.entries(funding.use_of_funds as Record<string, string>).map(([k, v]) => (
                <p key={k} className="text-xs text-muted dark:text-slate-400 capitalize">{k.replace(/_/g,' ')}: {v}</p>
              ))}
            </div>
          )}
        </Card>
      )}

      <XAIPanel xai={output.xai_metadata} />
    </div>
  )
}
