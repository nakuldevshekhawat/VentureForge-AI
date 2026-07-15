/** Shared reusable UI primitives */
import React from 'react'
import clsx from 'clsx'

// ── Spinner ────────────────────────────────────────────────────────────────────
export function Spinner({ size = 20 }: { size?: number }) {
  return (
    <svg
      width={size}
      height={size}
      viewBox="0 0 24 24"
      className="animate-spin text-brand-500"
      fill="none"
      stroke="currentColor"
      strokeWidth={2}
    >
      <circle cx="12" cy="12" r="10" strokeOpacity={0.25} />
      <path d="M12 2a10 10 0 0 1 10 10" />
    </svg>
  )
}

// ── Badge ──────────────────────────────────────────────────────────────────────
type BadgeVariant = 'blue' | 'green' | 'amber' | 'red' | 'purple' | 'gray'
const badgeVariants: Record<BadgeVariant, string> = {
  blue:   'bg-blue-100 dark:bg-blue-500/15 text-blue-700 dark:text-blue-300',
  green:  'bg-green-100 dark:bg-green-500/15 text-green-700 dark:text-green-300',
  amber:  'bg-amber-100 dark:bg-amber-500/15 text-amber-700 dark:text-amber-300',
  red:    'bg-red-100 dark:bg-red-500/15 text-red-700 dark:text-red-300',
  purple: 'bg-purple-100 dark:bg-purple-500/15 text-purple-700 dark:text-purple-300',
  gray:   'bg-gray-100 dark:bg-slate-700/60 text-gray-600 dark:text-slate-400',
}
export function Badge({ children, variant = 'blue' }: { children: React.ReactNode; variant?: BadgeVariant }) {
  return (
    <span className={clsx('inline-flex items-center px-2.5 py-0.5 rounded-full text-xs font-medium', badgeVariants[variant])}>
      {children}
    </span>
  )
}

// ── ConfidenceBadge ────────────────────────────────────────────────────────────
const confMap = { high: 'green', medium: 'amber', low: 'red' } as const
export function ConfidenceBadge({ level }: { level: 'high' | 'medium' | 'low' }) {
  return <Badge variant={confMap[level]}>{level.toUpperCase()} confidence</Badge>
}

// ── Card ───────────────────────────────────────────────────────────────────────
export function Card({ children, className }: { children: React.ReactNode; className?: string }) {
  return (
    <div className={clsx(
      'bg-white dark:bg-slate-800 border border-border dark:border-slate-700/60 rounded-lg p-5',
      className
    )}>
      {children}
    </div>
  )
}

// ── SectionHeading ─────────────────────────────────────────────────────────────
export function SectionHeading({ children }: { children: React.ReactNode }) {
  return (
    <h3 className="text-sm font-semibold text-gray-900 dark:text-slate-100 mb-3 uppercase tracking-wide">
      {children}
    </h3>
  )
}

// ── EmptyState ─────────────────────────────────────────────────────────────────
export function EmptyState({ icon, title, description }: { icon: React.ReactNode; title: string; description?: string }) {
  return (
    <div className="flex flex-col items-center justify-center py-16 text-center">
      <div className="w-12 h-12 rounded-full bg-surface dark:bg-slate-800 flex items-center justify-center mb-4 text-muted dark:text-slate-500">
        {icon}
      </div>
      <p className="text-sm font-medium text-gray-900 dark:text-slate-100 mb-1">{title}</p>
      {description && <p className="text-xs text-muted dark:text-slate-500 max-w-xs">{description}</p>}
    </div>
  )
}

// ── ProgressBar ────────────────────────────────────────────────────────────────
export function ProgressBar({ value, max = 100 }: { value: number; max?: number }) {
  const pct = Math.min(100, (value / max) * 100)
  return (
    <div className="w-full h-1.5 bg-surface dark:bg-slate-800 rounded-full overflow-hidden">
      <div
        className="h-full bg-brand-500 rounded-full transition-all duration-300"
        style={{ width: `${pct}%` }}
      />
    </div>
  )
}

// ── Textarea ───────────────────────────────────────────────────────────────────
export function Textarea({
  value,
  onChange,
  placeholder,
  rows = 4,
  className,
}: {
  value: string
  onChange: (v: string) => void
  placeholder?: string
  rows?: number
  className?: string
}) {
  return (
    <textarea
      className={clsx('input resize-none', className)}
      rows={rows}
      value={value}
      onChange={(e) => onChange(e.target.value)}
      placeholder={placeholder}
    />
  )
}
