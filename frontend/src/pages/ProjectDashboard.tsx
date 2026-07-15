/**
 * ProjectDashboard — Lists all user projects with status and quick actions.
 */
import React, { useEffect, useState } from 'react'
import { useNavigate } from 'react-router-dom'
import { Plus, FolderOpen, ExternalLink, Trash2, Clock } from 'lucide-react'
import { format, parseISO } from 'date-fns'
import { projectsApi } from '@/services/api'
import { Badge, EmptyState, Spinner } from '@/components/ui/Primitives'
import type { Project } from '@/types'

const STAGE_VARIANT: Record<string, 'blue' | 'green' | 'amber' | 'purple'> = {
  idea: 'blue', mvp: 'green', growth: 'amber', scale: 'purple',
}
const STATUS_VARIANT: Record<string, 'gray' | 'green' | 'amber'> = {
  draft: 'gray', complete: 'green', archived: 'amber',
}

export default function ProjectDashboard() {
  const navigate = useNavigate()
  const [projects, setProjects] = useState<Project[]>([])
  const [loading, setLoading] = useState(true)
  const [error, setError] = useState('')

  const fetchProjects = async () => {
    try {
      const data = await projectsApi.list()
      setProjects(data)
    } catch (err) {
      setError((err as Error).message)
    } finally {
      setLoading(false)
    }
  }

  useEffect(() => { fetchProjects() }, [])

  const handleDelete = async (id: string, e: React.MouseEvent) => {
    e.stopPropagation()
    if (!confirm('Archive this project?')) return
    await projectsApi.delete(id)
    setProjects((prev) => prev.filter((p) => p.project_id !== id))
  }

  return (
    <div className="max-w-4xl mx-auto px-6 py-10">
      {/* Header */}
      <div className="flex items-center justify-between mb-6">
        <div>
          <h1 className="text-xl font-bold text-gray-900 dark:text-slate-100">My Projects</h1>
          <p className="text-sm text-muted dark:text-slate-400">{projects.length} project{projects.length !== 1 ? 's' : ''}</p>
        </div>
        <button onClick={() => navigate('/')} className="btn-primary flex items-center gap-2">
          <Plus size={15} /> New Project
        </button>
      </div>

      {/* States */}
      {loading && (
        <div className="flex items-center justify-center py-20">
          <Spinner size={28} />
        </div>
      )}

      {!loading && error && (
        <div className="bg-red-50 dark:bg-red-950/20 border border-red-200 dark:border-red-900/50 rounded-lg p-4 text-sm text-red-700 dark:text-red-400">{error}</div>
      )}

      {!loading && !error && projects.length === 0 && (
        <EmptyState
          icon={<FolderOpen size={24} />}
          title="No projects yet"
          description="Go to Home and enter your startup idea to generate your first blueprint."
        />
      )}

      {!loading && projects.length > 0 && (
        <div className="space-y-3">
          {projects.map((project) => (
            <div
              key={project.project_id}
              onClick={() => navigate(`/projects/${project.project_id}/blueprint`)}
              className="bg-white dark:bg-slate-900 border border-border dark:border-slate-700/60 rounded-lg p-4 hover:border-brand-300 dark:hover:border-brand-500/40 hover:shadow-sm dark:hover:shadow-lg dark:hover:shadow-black/20 transition-all cursor-pointer group"
            >
              <div className="flex items-start justify-between gap-3">
                <div className="flex-1 min-w-0">
                  <div className="flex items-center gap-2 mb-1">
                    <h3 className="text-sm font-semibold text-gray-900 dark:text-slate-100 group-hover:text-brand-600 dark:group-hover:text-brand-400 truncate">
                      {project.project_name}
                    </h3>
                    <Badge variant={STAGE_VARIANT[project.stage] ?? 'blue'}>{project.stage}</Badge>
                    <Badge variant={STATUS_VARIANT[project.status] ?? 'gray'}>{project.status}</Badge>
                  </div>
                  <p className="text-xs text-muted dark:text-slate-400 line-clamp-2">{project.idea_summary}</p>
                  <div className="flex items-center gap-3 mt-2 text-xs text-muted dark:text-slate-500">
                    <span>{project.industry.toUpperCase()}</span>
                    <span>·</span>
                    <span>{project.geography}</span>
                    <span>·</span>
                    <Clock size={11} className="inline" />
                    <span>{format(parseISO(project.updated_at), 'MMM d, yyyy')}</span>
                  </div>
                </div>

                <div className="flex items-center gap-2 flex-shrink-0">
                  <button
                    onClick={(e) => { e.stopPropagation(); navigate(`/projects/${project.project_id}/blueprint`) }}
                    className="p-1.5 text-muted dark:text-slate-500 hover:text-brand-600 dark:hover:text-brand-400 hover:bg-brand-50 dark:hover:bg-brand-500/10 rounded transition-colors"
                  >
                    <ExternalLink size={14} />
                  </button>
                  <button
                    onClick={(e) => handleDelete(project.project_id, e)}
                    className="p-1.5 text-muted dark:text-slate-500 hover:text-red-600 dark:hover:text-red-400 hover:bg-red-50 dark:hover:bg-red-500/10 rounded transition-colors"
                  >
                    <Trash2 size={14} />
                  </button>
                </div>
              </div>
            </div>
          ))}
        </div>
      )}
    </div>
  )
}
