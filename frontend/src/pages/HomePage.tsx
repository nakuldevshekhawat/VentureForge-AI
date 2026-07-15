/**
 * HomePage — Landing dashboard.
 * Shows a quick-start idea form + stats summary.
 */
import React, { useState } from 'react'
import { useNavigate } from 'react-router-dom'
import { Zap, Sparkles, TrendingUp, Shield, DollarSign, Presentation } from 'lucide-react'
import { useAuth } from '@/context/AuthContext'
import { projectsApi } from '@/services/api'
import { Textarea } from '@/components/ui/Primitives'
import type { CreateProjectPayload, ProjectStage } from '@/types'

const FEATURES = [
  { Icon: TrendingUp,  label: 'Market Intelligence',    desc: 'TAM/SAM/SOM, competitors, customer personas' },
  { Icon: Sparkles,    label: 'Business Model Canvas',  desc: '9-block BMC + revenue model + pricing' },
  { Icon: DollarSign,  label: 'Financial Projections',  desc: '3-year P&L, unit economics, funding ask' },
  { Icon: Shield,      label: 'Legal & Risk Analysis',  desc: 'Entity structure, regulatory risks, IP checklist' },
  { Icon: Presentation,label: 'Investor Pitch Deck',    desc: '10-slide narrative + executive summary' },
]

const SAMPLE_IDEAS = [
  'An AI tutoring platform for rural India that delivers K-12 curriculum in vernacular languages via conversational AI for ₹299/month',
  'A SaaS tool for Indian SMBs to automate GST compliance and filing with real-time tax advisory powered by AI',
  'A B2B marketplace connecting tier-2 city farmers directly with urban grocery chains, eliminating 3 layers of middlemen',
]

export default function HomePage() {
  const { user } = useAuth()
  const navigate = useNavigate()
  const [idea, setIdea] = useState('')
  const [projectName, setProjectName] = useState('')
  const [industry, setIndustry] = useState('saas')
  const [stage, setStage] = useState<ProjectStage>('idea')
  const [geography, setGeography] = useState('India')
  const [loading, setLoading] = useState(false)
  const [error, setError] = useState('')

  const handleSubmit = async (e: React.FormEvent) => {
    e.preventDefault()
    if (!idea.trim() || !projectName.trim()) return
    setLoading(true); setError('')
    try {
      const payload: CreateProjectPayload = {
        project_name: projectName,
        idea_summary: idea,
        industry,
        stage,
        geography,
      }
      const project = await projectsApi.create(payload)
      navigate(`/projects/${project.project_id}/blueprint`)
    } catch (err) {
      setError((err as Error).message)
      setLoading(false)
    }
  }

  return (
    <div className="max-w-3xl mx-auto px-6 py-10">
      {/* Header */}
      <div className="mb-8">
        <div className="flex items-center gap-2 mb-3">
          <div className="w-8 h-8 bg-brand-500 rounded-lg flex items-center justify-center shadow-sm shadow-brand-500/30">
            <Zap size={16} className="text-white" />
          </div>
          <span className="text-xs font-semibold text-brand-600 dark:text-brand-400 uppercase tracking-wider">VentureForge AI</span>
        </div>
        <h1 className="text-2xl font-bold text-gray-900 dark:text-slate-100 mb-2">
          Hello, {user?.name?.split(' ')[0] ?? 'Founder'} 👋
        </h1>
        <p className="text-muted dark:text-slate-400 text-sm">
          Transform your startup idea into a complete business blueprint in minutes using IBM Granite LLM.
        </p>
      </div>

      {/* Idea form */}
      <form onSubmit={handleSubmit} className="bg-white dark:bg-slate-900 border border-border dark:border-slate-700/60 rounded-xl p-6 mb-8 shadow-sm dark:shadow-lg dark:shadow-black/20">
        <h2 className="text-sm font-semibold text-gray-900 dark:text-slate-100 mb-4">Generate a Startup Blueprint</h2>

        <div className="mb-4">
          <label className="block text-xs font-medium text-gray-700 dark:text-slate-300 mb-1.5">Project Name</label>
          <input
            className="input"
            placeholder="e.g., EduSpark AI"
            value={projectName}
            onChange={(e) => setProjectName(e.target.value)}
            required
            minLength={3}
          />
        </div>

        <div className="mb-4">
          <label className="block text-xs font-medium text-gray-700 dark:text-slate-300 mb-1.5">Startup Idea</label>
          <Textarea
            value={idea}
            onChange={setIdea}
            placeholder="Describe your startup idea in detail — what problem it solves, who it targets, and how it makes money…"
            rows={5}
          />
          <p className="text-xs text-muted dark:text-slate-500 mt-1">{idea.length}/3000 characters · min 20</p>
        </div>

        <div className="grid grid-cols-3 gap-3 mb-5">
          <div>
            <label className="block text-xs font-medium text-gray-700 dark:text-slate-300 mb-1.5">Industry</label>
            <select className="input" value={industry} onChange={(e) => setIndustry(e.target.value)}>
              {['saas','fintech','edtech','healthtech','ecommerce','ai_ml','logistics','agtech','other'].map(v => (
                <option key={v} value={v}>{v.toUpperCase()}</option>
              ))}
            </select>
          </div>
          <div>
            <label className="block text-xs font-medium text-gray-700 dark:text-slate-300 mb-1.5">Stage</label>
            <select className="input" value={stage} onChange={(e) => setStage(e.target.value as ProjectStage)}>
              {(['idea','mvp','growth','scale'] as const).map(v => (
                <option key={v} value={v}>{v.charAt(0).toUpperCase()+v.slice(1)}</option>
              ))}
            </select>
          </div>
          <div>
            <label className="block text-xs font-medium text-gray-700 dark:text-slate-300 mb-1.5">Geography</label>
            <select className="input" value={geography} onChange={(e) => setGeography(e.target.value)}>
              {['India','USA','Global','Southeast Asia','Europe','UAE'].map(v => (
                <option key={v} value={v}>{v}</option>
              ))}
            </select>
          </div>
        </div>

        {error && <p className="text-xs text-red-600 dark:text-red-400 mb-3">{error}</p>}

        <button
          type="submit"
          disabled={loading || idea.length < 20 || !projectName.trim()}
          className="btn-primary w-full py-2.5 flex items-center justify-center gap-2"
        >
          {loading ? 'Creating project…' : 'Generate Blueprint'}
          {!loading && <Sparkles size={15} />}
        </button>

        {/* Sample ideas */}
        <div className="mt-4">
          <p className="text-xs text-muted dark:text-slate-500 mb-2">Try a sample idea:</p>
          <div className="space-y-1.5">
            {SAMPLE_IDEAS.map((s, i) => (
              <button
                key={i}
                type="button"
                onClick={() => { setIdea(s); setProjectName(`Sample Project ${i+1}`) }}
                className="w-full text-left text-xs px-3 py-2 rounded-lg border border-border dark:border-slate-700/60 text-muted dark:text-slate-400 hover:bg-surface dark:hover:bg-slate-800 hover:text-gray-900 dark:hover:text-slate-100 hover:border-brand-300 dark:hover:border-brand-500/40 transition-all line-clamp-2"
              >
                {s}
              </button>
            ))}
          </div>
        </div>
      </form>

      {/* Feature grid */}
      <div>
        <h2 className="text-sm font-semibold text-gray-900 dark:text-slate-100 mb-4">What gets generated</h2>
        <div className="grid grid-cols-1 md:grid-cols-2 gap-3">
          {FEATURES.map(({ Icon, label, desc }) => (
            <div
              key={label}
              className="flex gap-3 p-4 bg-white dark:bg-slate-900 border border-border dark:border-slate-700/60 rounded-lg hover:border-brand-300 dark:hover:border-brand-500/40 hover:shadow-sm transition-all"
            >
              <Icon size={16} className="text-brand-500 dark:text-brand-400 flex-shrink-0 mt-0.5" />
              <div>
                <p className="text-sm font-medium text-gray-900 dark:text-slate-100">{label}</p>
                <p className="text-xs text-muted dark:text-slate-400 mt-0.5">{desc}</p>
              </div>
            </div>
          ))}
        </div>
        <p className="text-xs text-muted dark:text-slate-600 text-center mt-5">
          Powered by IBM Granite 13B · watsonx.ai · Milvus RAG · LangGraph Multi-Agent
        </p>
      </div>
    </div>
  )
}
