/**
 * BlueprintViewer — Main blueprint generation + display page.
 * Left: section tabs with full content + XAI panels.
 * Right: ProgressTracker (during generation) + ChatInterface (after).
 */
import React, { useCallback, useEffect, useState } from 'react'
import { useParams, useNavigate } from 'react-router-dom'
import {
  TrendingUp, Shapes, DollarSign, Scale, Presentation,
  Download, RefreshCw, ChevronLeft, Cpu
} from 'lucide-react'
import { projectsApi, blueprintApi } from '@/services/api'
import { useGenerate } from '@/hooks/useGenerate'
import ProgressTracker from '@/components/ProgressTracker'
import ChatInterface from '@/components/ChatInterface'
import MarketIntelSection from '@/components/blueprint/MarketIntelSection'
import BusinessModelSection from '@/components/blueprint/BusinessModelSection'
import FinancialSection from '@/components/blueprint/FinancialSection'
import LegalRiskSection from '@/components/blueprint/LegalRiskSection'
import PitchSection from '@/components/blueprint/PitchSection'
import { Spinner, Badge } from '@/components/ui/Primitives'
import type { Blueprint, Project, SectionKey } from '@/types'

const TABS: { key: SectionKey; label: string; Icon: React.ElementType }[] = [
  { key: 'market_intel',    label: 'Market',    Icon: TrendingUp },
  { key: 'business_model',  label: 'Biz Model', Icon: Shapes },
  { key: 'financial_model', label: 'Financials', Icon: DollarSign },
  { key: 'legal_risk',      label: 'Legal',     Icon: Scale },
  { key: 'pitch_narrative', label: 'Pitch',     Icon: Presentation },
]

function SectionRenderer({ sectionKey, blueprint }: { sectionKey: SectionKey; blueprint: Blueprint }) {
  const output = blueprint.sections[sectionKey]
  if (!output) return <div className="py-12 text-center text-sm text-muted">This section was not generated yet.</div>

  switch (sectionKey) {
    case 'market_intel':    return <MarketIntelSection output={output} />
    case 'business_model':  return <BusinessModelSection output={output} />
    case 'financial_model': return <FinancialSection output={output} />
    case 'legal_risk':      return <LegalRiskSection output={output} />
    case 'pitch_narrative': return <PitchSection output={output} />
    default:                return null
  }
}

export default function BlueprintViewer() {
  const { id: projectId } = useParams<{ id: string }>()
  const navigate = useNavigate()

  const [project, setProject] = useState<Project | null>(null)
  const [blueprint, setBlueprint] = useState<Blueprint | null>(null)
  const [activeTab, setActiveTab] = useState<SectionKey>('market_intel')
  const [pageLoading, setPageLoading] = useState(true)
  const [exportLoading, setExportLoading] = useState(false)

  const handleBlueprintReady = useCallback((bp: Blueprint) => {
    setBlueprint(bp)
  }, [])

  const { steps, isGenerating, error: genError, generate, cancel } = useGenerate({
    projectId: projectId!,
    onBlueprint: handleBlueprintReady,
  })

  // Load project + existing blueprint on mount
  useEffect(() => {
    if (!projectId) return
    Promise.all([
      projectsApi.get(projectId),
      blueprintApi.getLatest(projectId).catch(() => null),
    ]).then(([proj, bp]) => {
      setProject(proj)
      if (bp) setBlueprint(bp)
    }).finally(() => setPageLoading(false))
  }, [projectId])

  const handleGenerate = () => {
    generate(['market_intel', 'business_model', 'financial_model', 'legal_risk', 'pitch_narrative'])
  }

  const handleExport = async () => {
    if (!projectId || !blueprint) return
    setExportLoading(true)
    try {
      const { download_url } = await blueprintApi.getExportUrl(projectId)
      window.open(download_url, '_blank')
    } catch { /* ignore */ }
    finally { setExportLoading(false) }
  }

  if (pageLoading) {
    return (
      <div className="flex items-center justify-center h-screen">
        <Spinner size={32} />
      </div>
    )
  }

  return (
    <div className="flex flex-col h-screen overflow-hidden bg-white dark:bg-slate-950 text-gray-900 dark:text-slate-100 transition-colors duration-200">
      {/* Top bar */}
      <div className="flex items-center justify-between px-6 py-3 bg-white border-b border-border dark:bg-slate-900 dark:border-slate-800 flex-shrink-0 transition-colors duration-200">
        <div className="flex items-center gap-3">
          <button
            onClick={() => navigate('/projects')}
            className="p-1 text-muted hover:text-gray-900 dark:hover:text-slate-150 rounded transition-colors"
          >
            <ChevronLeft size={18} />
          </button>
          <div>
            <h1 className="text-sm font-semibold text-gray-900 dark:text-slate-100">{project?.project_name ?? 'Blueprint'}</h1>
            <div className="flex items-center gap-2 mt-0.5">
              {project && <Badge variant="blue">{project.industry.toUpperCase()}</Badge>}
              {project && <Badge variant="gray">{project.geography}</Badge>}
              {blueprint && (
                <span className="text-xs text-muted dark:text-slate-400">v{blueprint.version} · {blueprint.total_tokens_used.toLocaleString()} tokens</span>
              )}
            </div>
          </div>
        </div>

        <div className="flex items-center gap-2">
          {blueprint && (
            <button
              onClick={handleExport}
              disabled={exportLoading}
              className="btn-ghost flex items-center gap-1.5 text-xs py-1.5 px-3"
            >
              {exportLoading ? <Spinner size={12} /> : <Download size={13} />}
              Export
            </button>
          )}
          <button
            onClick={isGenerating ? cancel : handleGenerate}
            disabled={false}
            className={`flex items-center gap-1.5 text-xs py-1.5 px-3 rounded-md font-medium transition-colors ${
              isGenerating
                ? 'bg-red-50 text-red-600 border border-red-200 dark:bg-red-950/20 dark:border-red-900/50 dark:text-red-400 hover:bg-red-100 dark:hover:bg-red-950/40'
                : 'btn-primary'
            }`}
          >
            {isGenerating ? (
              <><Spinner size={12} /> Cancel</>
            ) : (
              <><RefreshCw size={13} /> {blueprint ? 'Re-generate' : 'Generate Blueprint'}</>
            )}
          </button>
        </div>
      </div>

      {/* Body */}
      <div className="flex flex-1 overflow-hidden">
        {/* Left: content area */}
        <div className="flex-1 flex flex-col overflow-hidden">
          {/* Section tabs */}
          <div className="flex border-b border-border bg-white dark:bg-slate-900 dark:border-slate-800 flex-shrink-0 px-6 transition-colors duration-200">
            {TABS.map(({ key, label, Icon }) => {
              const hasData = !!blueprint?.sections[key]
              return (
                <button
                   key={key}
                   onClick={() => setActiveTab(key)}
                   className={`flex items-center gap-1.5 px-4 py-3 text-xs font-medium border-b-2 transition-colors ${
                     activeTab === key
                       ? 'border-brand-500 text-brand-600 dark:text-brand-400'
                       : 'border-transparent text-muted dark:text-slate-400 hover:text-gray-900 dark:hover:text-slate-100'
                   }`}
                >
                  <Icon size={13} />
                  {label}
                  {hasData && <span className="w-1.5 h-1.5 rounded-full bg-green-400 ml-0.5" />}
                </button>
              )
            })}
          </div>

          {/* Section content */}
          <div className="flex-1 overflow-y-auto px-6 py-5 bg-white dark:bg-slate-950 transition-colors duration-200">
            {blueprint ? (
              <SectionRenderer sectionKey={activeTab} blueprint={blueprint} />
            ) : isGenerating ? (
              <div className="flex flex-col items-center justify-center py-20 gap-4">
                <div className="flex items-center gap-2 text-muted dark:text-slate-400">
                  <Cpu size={20} className="text-brand-500 animate-pulse" />
                  <span className="text-sm">Agents are working on your blueprint…</span>
                </div>
              </div>
            ) : (
              <div className="flex flex-col items-center justify-center py-20 text-center">
                <div className="w-14 h-14 bg-surface dark:bg-slate-800 rounded-full flex items-center justify-center mb-4">
                  <Presentation size={24} className="text-muted dark:text-slate-400" />
                </div>
                <p className="text-sm font-medium text-gray-900 dark:text-slate-200 mb-1">No blueprint yet</p>
                <p className="text-xs text-muted dark:text-slate-450 mb-4">Click Generate to run all 5 AI agents</p>
                <button onClick={handleGenerate} className="btn-primary">
                  Generate Blueprint
                </button>
              </div>
            )}

            {genError && (
              <div className="mt-4 bg-red-50 dark:bg-red-950/20 border border-red-200 dark:border-red-900/50 rounded-lg p-3 text-xs text-red-700 dark:text-red-400">
                Error: {genError}
              </div>
            )}
          </div>
        </div>

        {/* Right: progress + chat panel */}
        <div className="w-80 flex-shrink-0 border-l border-border dark:border-slate-800 bg-white dark:bg-slate-900 flex flex-col overflow-hidden transition-colors duration-200">
          {/* Progress tracker */}
          <div className="p-4 border-b border-border dark:border-slate-800 flex-shrink-0">
            <ProgressTracker steps={steps} isGenerating={isGenerating} />
          </div>

          {/* XAI summary */}
          {blueprint?.xai_summary && (
            <div className="px-4 py-3 bg-surface dark:bg-slate-800/30 border-b border-border dark:border-slate-800 flex-shrink-0">
              <p className="text-xs font-semibold text-gray-700 dark:text-slate-200 mb-1.5">Blueprint Summary</p>
              <p className="text-xs text-muted dark:text-slate-400">
                {blueprint.xai_summary.agents_used?.length ?? 0} agents · {blueprint.xai_summary.total_sources_cited} KB sources · {blueprint.generation_time_seconds}s
              </p>
              <div className="flex items-center gap-1.5 mt-1.5">
                <span className={`text-xs px-1.5 py-0.5 rounded font-medium ${
                  blueprint.xai_summary.overall_confidence === 'high' ? 'bg-green-100 text-green-700 dark:bg-green-950/40 dark:text-green-400' :
                  blueprint.xai_summary.overall_confidence === 'medium' ? 'bg-amber-100 text-amber-700 dark:bg-amber-950/40 dark:text-amber-400' :
                  'bg-red-100 text-red-700 dark:bg-red-950/40 dark:text-red-400'
                }`}>
                  {blueprint.xai_summary.overall_confidence?.toUpperCase()} confidence
                </span>
              </div>
            </div>
          )}

          {/* Chat interface */}
          {blueprint && (
            <div className="flex-1 overflow-hidden">
              <ChatInterface projectId={projectId!} />
            </div>
          )}
        </div>
      </div>
    </div>
  )
}
