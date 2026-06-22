import React from 'react'

const VERDICT_STYLES = {
  PASS: 'bg-emerald-100 text-emerald-800 ring-emerald-600/20',
  FAIL: 'bg-rose-100 text-rose-700 ring-rose-600/20',
  INCOMPLETE: 'bg-amber-100 text-amber-800 ring-amber-600/20',
}

export function VerdictBadge({ verdict }) {
  const cls = VERDICT_STYLES[verdict] || 'bg-slate-100 text-slate-600 ring-slate-500/20'
  return (
    <span
      className={`inline-flex items-center rounded px-2 py-0.5 text-xs font-semibold uppercase tracking-wide ring-1 ring-inset ${cls}`}
    >
      {verdict || 'N/A'}
    </span>
  )
}

const STATUS_STYLES = {
  ok: 'bg-emerald-100 text-emerald-800 ring-emerald-600/20',
  estimated: 'bg-blue-100 text-blue-800 ring-blue-600/20',
  modeled: 'bg-slate-200 text-slate-700 ring-slate-500/20',
  unverified: 'bg-amber-100 text-amber-800 ring-amber-600/20',
  missing: 'bg-rose-100 text-rose-700 ring-rose-600/20',
}

export function StatusBadge({ status }) {
  const cls = STATUS_STYLES[status] || 'bg-slate-100 text-slate-600 ring-slate-500/20'
  return (
    <span
      className={`inline-flex items-center rounded px-1.5 py-0.5 text-[10px] font-semibold uppercase tracking-wide ring-1 ring-inset ${cls}`}
    >
      {status || 'unknown'}
    </span>
  )
}

// Generic pill for arbitrary short text (market type, regulation, etc.)
export function Pill({ children, tone = 'slate' }) {
  const tones = {
    slate: 'bg-slate-100 text-slate-700',
    indigo: 'bg-indigo-100 text-indigo-700',
    teal: 'bg-teal-100 text-teal-700',
  }
  return (
    <span className={`inline-flex items-center rounded px-2 py-0.5 text-xs font-medium ${tones[tone] || tones.slate}`}>
      {children}
    </span>
  )
}
