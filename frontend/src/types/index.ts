/** Shared TypeScript types for VentureForge AI frontend */

// ── Auth ─────────────────────────────────────────────────────────────────────
export interface User {
  user_id: string
  email: string
  name: string
  plan: 'lite' | 'pro'
}

// ── Projects ──────────────────────────────────────────────────────────────────
export type ProjectStage = 'idea' | 'mvp' | 'growth' | 'scale'
export type ProjectStatus = 'draft' | 'complete' | 'archived'

export interface Project {
  project_id: string
  project_name: string
  idea_summary: string
  industry: string
  stage: ProjectStage
  geography: string
  status: ProjectStatus
  created_at: string
  updated_at: string
}

export interface CreateProjectPayload {
  project_name: string
  idea_summary: string
  industry: string
  stage: ProjectStage
  geography: string
  preferences?: Record<string, unknown>
}

// ── Blueprint ─────────────────────────────────────────────────────────────────
export type SectionKey =
  | 'market_intel'
  | 'business_model'
  | 'financial_model'
  | 'legal_risk'
  | 'pitch_narrative'

export interface SourceCitation {
  chunk_id: string
  document: string
  corpus_type: string
  relevance_score: number
  excerpt: string
}

export interface XAIMetadata {
  agent: string
  model: string
  reasoning_steps: string[]
  sources: SourceCitation[]
  assumptions: string[]
  confidence_level: 'high' | 'medium' | 'low'
  disclaimer: string
}

export interface AgentOutput {
  agent_name: string
  section: string
  content: Record<string, unknown>
  xai_metadata: XAIMetadata
  token_usage: { prompt_tokens: number; completion_tokens: number; total_tokens: number }
}

export interface XAISummary {
  agents_used: string[]
  total_sources_cited: number
  top_sources: SourceCitation[]
  confidence_distribution: Record<string, number>
  overall_confidence: 'high' | 'medium' | 'low'
  disclaimer: string
}

export interface Blueprint {
  blueprint_id: string
  project_id: string
  version: number
  created_at: string
  idea_summary: string
  sections: Partial<Record<SectionKey, AgentOutput>>
  xai_summary: XAISummary
  total_tokens_used: number
  generation_time_seconds: number
  download_url?: string
}

// ── SSE Events ────────────────────────────────────────────────────────────────
export type SSEEventType =
  | 'agent_started'
  | 'agent_progress'
  | 'agent_complete'
  | 'agent_error'
  | 'blueprint_ready'
  | 'chat_started'
  | 'chat_response'
  | 'section_updated'
  | 'chat_done'
  | 'error'

export interface SSEEvent {
  event: SSEEventType
  data: Record<string, unknown>
}

export interface AgentProgressStep {
  agent: string
  status: 'pending' | 'running' | 'complete' | 'error'
  section?: SectionKey
  message?: string
  step?: number
  total_steps?: number
}

// ── API responses ─────────────────────────────────────────────────────────────
export interface ApiError {
  error: string
  message: string
  trace_id?: string
}
