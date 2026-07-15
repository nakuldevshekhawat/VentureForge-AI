/** Legal Risk section renderer */
import React from 'react'
import { AlertTriangle, Shield, CheckSquare } from 'lucide-react'
import { Card, SectionHeading, Badge } from '@/components/ui/Primitives'
import XAIPanel from '@/components/XAIPanel'
import type { AgentOutput } from '@/types'

interface Props { output: AgentOutput }

const severityVariant = { high: 'red', medium: 'amber', low: 'green' } as const

export default function LegalRiskSection({ output }: Props) {
  const c = output.content as Record<string, unknown>
  const risks = (c.regulatory_risks as Record<string,string>[]) ?? []
  const ipChecklist = (c.ip_checklist as string[]) ?? []
  const registrations = (c.required_registrations as string[]) ?? []

  return (
    <div className="space-y-5">
      {/* Entity recommendation */}
      {!!c.recommended_entity && (
        <Card>
          <SectionHeading>Recommended Entity Structure</SectionHeading>
          <div className="flex items-start gap-3">
            <Shield size={20} className="text-brand-500 flex-shrink-0 mt-0.5" />
            <div>
              <p className="text-sm font-bold text-gray-900 dark:text-slate-100">{c.recommended_entity as string}</p>
              <p className="text-xs text-muted dark:text-slate-400 mt-1">{c.entity_rationale as string}</p>
            </div>
          </div>
          {registrations.length > 0 && (
            <div className="mt-4">
              <p className="text-xs font-semibold text-gray-700 dark:text-slate-300 mb-2">Required Registrations</p>
              {registrations.map((r, i) => (
                <p key={i} className="text-xs text-muted dark:text-slate-400 flex gap-1.5 mb-1"><span className="text-brand-500">→</span> {r}</p>
              ))}
            </div>
          )}
        </Card>
      )}

      {/* Risk matrix */}
      {risks.length > 0 && (
        <Card>
          <SectionHeading>Regulatory Risk Matrix</SectionHeading>
          <div className="space-y-3">
            {risks.map((risk, i) => (
              <div key={i} className="flex gap-3 p-3 border border-border dark:border-slate-700/60 rounded-md bg-white dark:bg-slate-800/40">
                <AlertTriangle size={16} className={`flex-shrink-0 mt-0.5 ${risk.severity === 'high' ? 'text-red-500' : risk.severity === 'medium' ? 'text-amber-500' : 'text-green-500'}`} />
                <div className="flex-1">
                  <div className="flex items-start justify-between gap-2">
                    <p className="text-sm font-medium text-gray-900 dark:text-slate-100">{risk.risk}</p>
                    <Badge variant={severityVariant[risk.severity as 'high'|'medium'|'low'] ?? 'gray'}>{risk.severity}</Badge>
                  </div>
                  {risk.applicable_law && <p className="text-xs text-muted dark:text-slate-400 mt-0.5">{risk.applicable_law}</p>}
                  {risk.mitigation && <p className="text-xs text-green-750 dark:text-green-400 mt-1">Mitigation: {risk.mitigation}</p>}
                </div>
              </div>
            ))}
          </div>
        </Card>
      )}

      {/* IP checklist */}
      {ipChecklist.length > 0 && (
        <Card>
          <SectionHeading>IP Protection Checklist</SectionHeading>
          <ul className="space-y-2">
            {ipChecklist.map((item, i) => (
              <li key={i} className="flex gap-2 text-sm text-gray-700 dark:text-slate-300">
                <CheckSquare size={14} className="text-brand-500 flex-shrink-0 mt-0.5" />
                {item}
              </li>
            ))}
          </ul>
        </Card>
      )}

      {/* Disclaimer */}
      {!!c.disclaimer && (
        <div className="bg-amber-50 dark:bg-amber-950/20 border border-amber-200 dark:border-amber-900/40 rounded-md p-4">
          <p className="text-xs text-amber-800 dark:text-amber-300">{c.disclaimer as string}</p>
        </div>
      )}

      <XAIPanel xai={output.xai_metadata} />
    </div>
  )
}
