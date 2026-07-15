import React, { useCallback, useState } from 'react'
import { streamGenerate } from '@/services/api'
import type { AgentProgressStep, Blueprint, SectionKey } from '@/types'

interface UseGenerateOptions {
  projectId: string
  onBlueprint: (bp: Blueprint) => void
}

const AGENT_STEPS: { agent: string; section: SectionKey; label: string }[] = [
  { agent: 'MarketIntelAgent',    section: 'market_intel',    label: 'Market Intelligence' },
  { agent: 'BusinessModelAgent',  section: 'business_model',  label: 'Business Model' },
  { agent: 'FinancialModelAgent', section: 'financial_model', label: 'Financial Model' },
  { agent: 'LegalRiskAgent',      section: 'legal_risk',      label: 'Legal & Risk' },
  { agent: 'PitchWriterAgent',    section: 'pitch_narrative', label: 'Pitch Narrative' },
]

function initSteps(): AgentProgressStep[] {
  return AGENT_STEPS.map((s) => ({
    agent: s.agent,
    status: 'pending',
    section: s.section,
    message: '',
  }))
}

export function useGenerate({ projectId, onBlueprint }: UseGenerateOptions) {
  const [steps, setSteps] = useState<AgentProgressStep[]>(initSteps)
  const [isGenerating, setIsGenerating] = useState(false)
  const [error, setError] = useState<string | null>(null)
  const [abortFn, setAbortFn] = useState<(() => void) | null>(null)

  const setStepStatus = useCallback(
    (agentName: string, patch: Partial<AgentProgressStep>) => {
      setSteps((prev) =>
        prev.map((s) => (s.agent === agentName ? { ...s, ...patch } : s))
      )
    },
    []
  )

  const generate = useCallback(
    (sections: SectionKey[], sessionId?: string) => {
      setError(null)
      setSteps(initSteps())
      setIsGenerating(true)

      const abort = streamGenerate(
        projectId,
        { sections, session_id: sessionId },
        {
          onEvent: ({ event, data }) => {
            const agent = data.agent as string | undefined
            if (event === 'agent_started' && agent) {
              setStepStatus(agent, { status: 'running', message: data.message as string })
            } else if (event === 'agent_progress' && agent) {
              setStepStatus(agent, { message: data.message as string })
            } else if (event === 'agent_complete' && agent) {
              setStepStatus(agent, { status: 'complete', message: '' })
            } else if (event === 'agent_error' && agent) {
              setStepStatus(agent, {
                status: 'error',
                message: data.message as string,
              })
            } else if (event === 'blueprint_ready') {
              // blueprint_ready carries the blueprint_id; we'll refetch in onDone
            }
          },
          onDone: () => {
            setIsGenerating(false)
            // Fetch the completed blueprint
            import('@/services/api').then(({ blueprintApi }) => {
              blueprintApi.getLatest(projectId).then(onBlueprint).catch(console.error)
            })
          },
          onError: (err) => {
            setIsGenerating(false)
            setError(err.message)
          },
        }
      )
      setAbortFn(() => abort)
      return abort
    },
    [projectId, setStepStatus, onBlueprint]
  )

  const cancel = useCallback(() => {
    abortFn?.()
    setIsGenerating(false)
  }, [abortFn])

  return { steps, isGenerating, error, generate, cancel }
}
