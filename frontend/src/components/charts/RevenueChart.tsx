/** RevenueChart — line chart for 3-year P&L projection */
import React from 'react'
import {
  LineChart, Line, XAxis, YAxis, CartesianGrid, Tooltip,
  Legend, ResponsiveContainer
} from 'recharts'

function parseVal(v: unknown): number {
  if (typeof v === 'number') return v
  if (!v) return 0
  const s = String(v).replace(/[$₹€£,]/g, '')
  const mult = s.endsWith('B') ? 1e9 : s.endsWith('M') ? 1e6 : s.endsWith('K') ? 1e3 : 1
  return parseFloat(s) * mult || 0
}

function fmtY(n: number): string {
  if (n >= 1e6) return `$${(n / 1e6).toFixed(1)}M`
  if (n >= 1e3) return `$${(n / 1e3).toFixed(0)}K`
  return `$${n}`
}

interface Props { projections: Record<string, unknown>[] }

export default function RevenueChart({ projections }: Props) {
  const data = projections.map((p) => ({
    name: `Year ${p.year}`,
    Revenue: parseVal(p.annual_revenue),
    Costs: parseVal(p.annual_costs),
    'Gross Profit': parseVal(p.gross_profit),
  }))

  return (
    <ResponsiveContainer width="100%" height={200}>
      <LineChart data={data} margin={{ top: 4, right: 8, bottom: 0, left: 0 }}>
        <CartesianGrid strokeDasharray="3 3" stroke="#e5e7eb" />
        <XAxis dataKey="name" tick={{ fontSize: 11 }} axisLine={false} tickLine={false} />
        <YAxis tickFormatter={fmtY} tick={{ fontSize: 10 }} axisLine={false} tickLine={false} width={52} />
        <Tooltip formatter={(v: number) => fmtY(v)} contentStyle={{ fontSize: 12, border: '1px solid #e5e7eb', borderRadius: 6 }} />
        <Legend wrapperStyle={{ fontSize: 11 }} />
        <Line type="monotone" dataKey="Revenue"      stroke="#10b981" strokeWidth={2} dot={{ r: 4 }} />
        <Line type="monotone" dataKey="Costs"        stroke="#ef4444" strokeWidth={2} dot={{ r: 4 }} />
        <Line type="monotone" dataKey="Gross Profit" stroke="#3b82d4" strokeWidth={2} dot={{ r: 4 }} />
      </LineChart>
    </ResponsiveContainer>
  )
}
