/** MarketSizeChart — bar chart showing TAM/SAM/SOM */
import React from 'react'
import { BarChart, Bar, XAxis, YAxis, Tooltip, ResponsiveContainer, Cell } from 'recharts'

function parseValue(v: string): number {
  if (!v || v === 'N/A') return 0
  const s = v.replace(/[$₹€£,]/g, '').trim()
  const mult = s.endsWith('T') ? 1e12 : s.endsWith('B') ? 1e9 : s.endsWith('M') ? 1e6 : s.endsWith('K') ? 1e3 : 1
  return parseFloat(s) * mult || 0
}

function fmtAxis(n: number): string {
  if (n >= 1e9) return `$${(n / 1e9).toFixed(1)}B`
  if (n >= 1e6) return `$${(n / 1e6).toFixed(0)}M`
  if (n >= 1e3) return `$${(n / 1e3).toFixed(0)}K`
  return `$${n}`
}

interface Props { tam: string; sam: string; som: string }

export default function MarketSizeChart({ tam, sam, som }: Props) {
  const data = [
    { name: 'TAM', value: parseValue(tam), label: tam, fill: '#3b82d4' },
    { name: 'SAM', value: parseValue(sam), label: sam, fill: '#7c5cd8' },
    { name: 'SOM', value: parseValue(som), label: som, fill: '#10b981' },
  ]

  if (data.every(d => d.value === 0)) {
    return <p className="text-xs text-muted py-4 text-center">Market size data not available</p>
  }

  return (
    <ResponsiveContainer width="100%" height={160}>
      <BarChart data={data} margin={{ top: 8, right: 8, bottom: 0, left: 0 }}>
        <XAxis dataKey="name" tick={{ fontSize: 11 }} axisLine={false} tickLine={false} />
        <YAxis tickFormatter={fmtAxis} tick={{ fontSize: 10 }} axisLine={false} tickLine={false} width={50} />
        <Tooltip
          formatter={((value: any, name: any, entry: any) => [entry.payload.label, '']) as any}
          contentStyle={{ fontSize: 12, border: '1px solid #e5e7eb', borderRadius: 6 }}
        />
        <Bar dataKey="value" radius={[4, 4, 0, 0]}>
          {data.map((entry, i) => <Cell key={i} fill={entry.fill} />)}
        </Bar>
      </BarChart>
    </ResponsiveContainer>
  )
}
