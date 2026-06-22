import React from 'react'
import { money } from '../format.js'

export default function SpendWidget({ spend }) {
  if (!spend) {
    return <div className="text-xs text-slate-400">spend: —</div>
  }
  const cap = Number(spend.cap) || 0
  const spent = Number(spend.spent) || 0
  const pct = cap > 0 ? Math.min(100, (spent / cap) * 100) : 0
  const near = cap > 0 && spent / cap >= 0.8
  const barColor = near ? 'bg-rose-500' : 'bg-emerald-500'

  return (
    <div className="min-w-[160px]">
      <div className="flex items-baseline justify-between text-xs">
        <span className="font-medium text-slate-600">Spend ({spend.month})</span>
        <span className={near ? 'font-semibold text-rose-600' : 'text-slate-500'}>
          {money(spent, { decimals: 2 })} / {money(cap, { decimals: 2 })}
        </span>
      </div>
      <div className="mt-1 h-2 w-full overflow-hidden rounded-full bg-slate-200">
        <div className={`h-full ${barColor} transition-all`} style={{ width: `${pct}%` }} />
      </div>
      {Array.isArray(spend.breakdown) && spend.breakdown.length > 0 && (
        <div className="mt-1 flex flex-wrap gap-x-2 text-[10px] text-slate-400">
          {spend.breakdown.map((b) => (
            <span key={b.source}>
              {b.source}: {b.calls} ({money(b.est_cost, { decimals: 2 })})
            </span>
          ))}
        </div>
      )}
    </div>
  )
}
