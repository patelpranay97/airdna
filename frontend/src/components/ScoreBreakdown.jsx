import React from 'react'
import { humanize } from '../format.js'

export default function ScoreBreakdown({ breakdown }) {
  const entries = breakdown ? Object.entries(breakdown) : []
  if (entries.length === 0) {
    return <div className="text-sm text-slate-400">No score breakdown available.</div>
  }

  const totalContribution = entries.reduce(
    (sum, [, v]) => sum + (Number(v?.contribution) || 0),
    0,
  )

  return (
    <div className="overflow-hidden rounded-md border border-slate-200">
      <table className="min-w-full divide-y divide-slate-100 text-sm">
        <thead className="bg-slate-50">
          <tr className="text-[11px] uppercase tracking-wide text-slate-500">
            <th className="px-3 py-1.5 text-left font-semibold">Metric</th>
            <th className="px-3 py-1.5 text-right font-semibold">Raw</th>
            <th className="px-3 py-1.5 text-right font-semibold">Normalized</th>
            <th className="px-3 py-1.5 text-right font-semibold">Weight</th>
            <th className="px-3 py-1.5 text-right font-semibold">Contribution</th>
          </tr>
        </thead>
        <tbody className="divide-y divide-slate-100">
          {entries.map(([key, v]) => (
            <tr key={key}>
              <td className="px-3 py-1.5 text-slate-700">{humanize(key)}</td>
              <td className="px-3 py-1.5 text-right tabular-nums text-slate-600">
                {v?.raw != null ? Number(v.raw).toFixed(2) : '—'}
              </td>
              <td className="px-3 py-1.5 text-right">
                <div className="flex items-center justify-end gap-2">
                  <span className="tabular-nums text-slate-600">
                    {v?.normalized != null ? Number(v.normalized).toFixed(1) : '—'}
                  </span>
                  <div className="h-1.5 w-12 overflow-hidden rounded-full bg-slate-200">
                    <div
                      className="h-full bg-indigo-400"
                      style={{ width: `${Math.min(100, Number(v?.normalized) || 0)}%` }}
                    />
                  </div>
                </div>
              </td>
              <td className="px-3 py-1.5 text-right tabular-nums text-slate-600">
                {v?.weight != null ? `${(Number(v.weight) * 100).toFixed(0)}%` : '—'}
              </td>
              <td className="px-3 py-1.5 text-right font-medium tabular-nums text-slate-800">
                {v?.contribution != null ? Number(v.contribution).toFixed(1) : '—'}
              </td>
            </tr>
          ))}
        </tbody>
        <tfoot>
          <tr className="bg-slate-50 font-semibold">
            <td className="px-3 py-1.5 text-slate-700" colSpan={4}>
              Total score
            </td>
            <td className="px-3 py-1.5 text-right tabular-nums text-slate-900">
              {totalContribution.toFixed(1)}
            </td>
          </tr>
        </tfoot>
      </table>
    </div>
  )
}
