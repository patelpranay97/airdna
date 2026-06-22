import React from 'react'
import { money, dateTime } from '../format.js'

const STATUS_STYLES = {
  done: 'bg-emerald-100 text-emerald-800',
  running: 'bg-blue-100 text-blue-800',
  paused: 'bg-amber-100 text-amber-800',
  error: 'bg-rose-100 text-rose-700',
}

export default function RecentRuns({ runs }) {
  return (
    <div className="rounded-lg border border-slate-200 bg-white">
      <div className="border-b border-slate-200 px-3 py-2 text-[11px] font-bold uppercase tracking-wide text-slate-500">
        Recent runs
      </div>
      {(!runs || runs.length === 0) && (
        <div className="px-3 py-4 text-sm text-slate-400">No runs yet.</div>
      )}
      {runs && runs.length > 0 && (
        <div className="max-h-72 overflow-y-auto">
          <table className="min-w-full divide-y divide-slate-100 text-sm">
            <thead className="bg-slate-50">
              <tr className="text-[11px] uppercase tracking-wide text-slate-500">
                <th className="px-3 py-1.5 text-left font-semibold">#</th>
                <th className="px-3 py-1.5 text-left font-semibold">Trigger</th>
                <th className="px-3 py-1.5 text-left font-semibold">Status</th>
                <th className="px-3 py-1.5 text-right font-semibold">Cand/Tested/Passed</th>
                <th className="px-3 py-1.5 text-right font-semibold">Cost</th>
                <th className="px-3 py-1.5 text-left font-semibold">Started</th>
              </tr>
            </thead>
            <tbody className="divide-y divide-slate-100">
              {runs.map((r) => (
                <tr key={r.id}>
                  <td className="px-3 py-1.5 text-slate-400">{r.id}</td>
                  <td className="px-3 py-1.5 text-slate-600">{r.trigger}</td>
                  <td className="px-3 py-1.5">
                    <span
                      className={`rounded px-1.5 py-0.5 text-[10px] font-semibold uppercase ${
                        STATUS_STYLES[r.status] || 'bg-slate-100 text-slate-600'
                      }`}
                    >
                      {r.status}
                    </span>
                  </td>
                  <td className="px-3 py-1.5 text-right tabular-nums text-slate-700">
                    {r.candidates}/{r.tested}/
                    <span className="font-semibold text-emerald-700">{r.passed}</span>
                  </td>
                  <td className="px-3 py-1.5 text-right tabular-nums text-slate-600">
                    {money(r.est_cost, { decimals: 2 })}
                  </td>
                  <td className="px-3 py-1.5 whitespace-nowrap text-[11px] text-slate-500">
                    {dateTime(r.started_at)}
                  </td>
                </tr>
              ))}
            </tbody>
          </table>
        </div>
      )}
    </div>
  )
}
