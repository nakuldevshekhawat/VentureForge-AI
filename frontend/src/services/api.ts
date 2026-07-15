/**
 * VentureForge AI — API Service Layer
 * Typed async wrappers for all backend endpoints.
 * In dev mode (VITE_API_URL unset), uses mock data if API is unavailable.
 */

import type {
  Blueprint,
  CreateProjectPayload,
  Project,
  SectionKey,
  XAIMetadata,
} from '@/types'

const BASE = import.meta.env.VITE_API_URL ?? '/api/v1'
const DEV_USER_HEADER: Record<string, string> = import.meta.env.DEV
  ? { 'X-Dev-User-ID': 'dev-user-001' }
  : {}

// ── HTTP helper ───────────────────────────────────────────────────────────────
async function req<T>(
  path: string,
  options: RequestInit = {}
): Promise<T> {
  const token = localStorage.getItem('vf_token')
  const headers: Record<string, string> = {
    'Content-Type': 'application/json',
    ...DEV_USER_HEADER,
    ...(token ? { Authorization: `Bearer ${token}` } : {}),
    ...(options.headers as Record<string, string> ?? {}),
  }
  const res = await fetch(`${BASE}${path}`, { ...options, headers })
  if (!res.ok) {
    const body = await res.json().catch(() => ({}))
    throw new Error(body.message ?? `HTTP ${res.status}`)
  }
  if (res.status === 204) return undefined as unknown as T
  return res.json() as Promise<T>
}

// ── Projects ──────────────────────────────────────────────────────────────────
export const projectsApi = {
  list: () => req<Project[]>('/projects'),
  get:  (id: string) => req<Project>(`/projects/${id}`),
  create: (payload: CreateProjectPayload) =>
    req<Project>('/projects', { method: 'POST', body: JSON.stringify(payload) }),
  update: (id: string, payload: Partial<CreateProjectPayload>) =>
    req<Project>(`/projects/${id}`, { method: 'PUT', body: JSON.stringify(payload) }),
  delete: (id: string) =>
    req<void>(`/projects/${id}`, { method: 'DELETE' }),
}

// ── Blueprints ────────────────────────────────────────────────────────────────
export const blueprintApi = {
  getLatest: (projectId: string) =>
    req<Blueprint>(`/projects/${projectId}/blueprints/latest`),
  getVersion: (projectId: string, version: number) =>
    req<Blueprint>(`/projects/${projectId}/blueprints/${version}`),
  getExportUrl: (projectId: string) =>
    req<{ download_url: string; version: number }>(
      `/projects/${projectId}/blueprints/export`
    ),
  explain: (projectId: string, version: number, section: SectionKey) =>
    req<XAIMetadata>(
      `/projects/${projectId}/blueprints/${version}/explain/${section}`
    ),
}

// ── Health ────────────────────────────────────────────────────────────────────
export const healthApi = {
  detailed: () =>
    req<{ status: string; checks: Record<string, boolean> }>('/health/detailed'),
}

// ── SSE streaming helper ──────────────────────────────────────────────────────
/**
 * Opens an EventSource-style SSE connection to the /generate endpoint.
 * The backend sends `event:` + `data:` pairs; we parse and dispatch to callbacks.
 *
 * Usage:
 *   const abort = streamGenerate(projectId, payload, {
 *     onEvent: (e) => ...,
 *     onDone: () => ...,
 *     onError: (e) => ...,
 *   })
 *   // call abort() to cancel
 */
export function streamGenerate(
  projectId: string,
  payload: { sections: SectionKey[]; preferences?: Record<string, unknown>; session_id?: string },
  callbacks: {
    onEvent: (event: { event: string; data: Record<string, unknown> }) => void
    onDone: () => void
    onError: (err: Error) => void
  }
): () => void {
  const controller = new AbortController()
  const token = localStorage.getItem('vf_token')

  fetch(`${BASE}/projects/${projectId}/generate`, {
    method: 'POST',
    headers: {
      'Content-Type': 'application/json',
      Accept: 'text/event-stream',
      ...DEV_USER_HEADER,
      ...(token ? { Authorization: `Bearer ${token}` } : {}),
    },
    body: JSON.stringify(payload),
    signal: controller.signal,
  })
    .then(async (res) => {
      if (!res.ok) throw new Error(`HTTP ${res.status}`)
      const reader = res.body!.getReader()
      const decoder = new TextDecoder()
      let buffer = ''

      while (true) {
        const { done, value } = await reader.read()
        if (done) break
        buffer += decoder.decode(value, { stream: true })
        const lines = buffer.split('\n')
        buffer = lines.pop() ?? ''

        let eventType = 'message'
        for (const line of lines) {
          if (line.startsWith('event:')) {
            eventType = line.slice(6).trim()
          } else if (line.startsWith('data:')) {
            try {
              const data = JSON.parse(line.slice(5).trim())
              callbacks.onEvent({ event: eventType, data })
            } catch {
              // ignore parse errors on non-JSON lines
            }
            eventType = 'message'
          }
        }
      }
      callbacks.onDone()
    })
    .catch((err: Error) => {
      if (err.name !== 'AbortError') callbacks.onError(err)
    })

  return () => controller.abort()
}

/** Same pattern for chat refinement SSE */
export function streamChat(
  projectId: string,
  payload: { session_id: string; message: string },
  callbacks: {
    onEvent: (event: { event: string; data: Record<string, unknown> }) => void
    onDone: () => void
    onError: (err: Error) => void
  }
): () => void {
  const controller = new AbortController()
  const token = localStorage.getItem('vf_token')

  fetch(`${BASE}/projects/${projectId}/chat`, {
    method: 'POST',
    headers: {
      'Content-Type': 'application/json',
      Accept: 'text/event-stream',
      ...DEV_USER_HEADER,
      ...(token ? { Authorization: `Bearer ${token}` } : {}),
    },
    body: JSON.stringify(payload),
    signal: controller.signal,
  })
    .then(async (res) => {
      if (!res.ok) throw new Error(`HTTP ${res.status}`)
      const reader = res.body!.getReader()
      const decoder = new TextDecoder()
      let buffer = ''
      let eventType = 'message'

      while (true) {
        const { done, value } = await reader.read()
        if (done) break
        buffer += decoder.decode(value, { stream: true })
        const lines = buffer.split('\n')
        buffer = lines.pop() ?? ''

        for (const line of lines) {
          if (line.startsWith('event:')) {
            eventType = line.slice(6).trim()
          } else if (line.startsWith('data:')) {
            try {
              const data = JSON.parse(line.slice(5).trim())
              callbacks.onEvent({ event: eventType, data })
            } catch { /* ignore */ }
            eventType = 'message'
          }
        }
      }
      callbacks.onDone()
    })
    .catch((err: Error) => {
      if (err.name !== 'AbortError') callbacks.onError(err)
    })

  return () => controller.abort()
}
