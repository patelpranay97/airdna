import React from 'react'
import { VerdictBadge, Pill } from './Badges.jsx'
import { money, percent, dateTime } from '../format.js'

const COLUMNS = [
  { key: 'rank', label: '#', sortable: false, align: 'left' },
  { key: 'city_name', label: 'City', sortable: true, align: 'left' },
  { key: 'state', label: 'State', sortable: true, align: 'left' },
  { key: 'verdict', label: 'Verdict', sortable: true, align: 'left' },
  { key: 'score', label: 'Score', sortable: true, align: 'left' },
  { key: 'confidence', label: 'Confidence', sortable: true, align: 'left' },
  { key: 'max_price', label: 'Max 1% Price', sortable: true, align: 'right' },
  { key: 'median_price', label: 'Local Median', sortable: true, align: 'right' },
  { key: 'market_type', label: 'Market type', sortable: true, align: 'left' },
  { key: 'regulation', label: 'Regulation', sortable: true, align: 'left' },
  { key: 'tested_at', label: 'Last tested', sortable: true, align: 'left' },
]

function SortIndicator({ active, dir }) {
  if (!active) return <span className="text-slate-300">↕</span>
  return <span className="text-indigo-600">{dir === 'asc' ? '↑' : '↓'}</span>
}

export default function CityTable({ rows, sort, onSort, onSelect, selectedKey }) {
  return (
    <div className="overflow-x-auto rounded-lg border border-slate-200 bg-white">
      <table className="min-w-full divide-y divide-slate-200 text-sm">
        <thead className="bg-slate-50">
          <tr>
            {COLUMNS.map((col) => (
              <th
                key={col.key}
                onClick={() => col.sortable && onSort(col.key)}
                className={`whitespace-nowrap px-3 py-2 ${
                  col.align === 'right' ? 'text-right' : 'text-left'
                } text-[11px] font-semibold uppercase tracking-wide text-slate-500 ${
                  col.sortable ? 'cursor-pointer select-none hover:text-slate-800' : ''
                }`}
              >
                <span className="inline-flex items-center gap-1">
                  {col.label}
                  {col.sortable && <SortIndicator active={sort.key === col.key} dir={sort.dir} />}
                </span>
              </th>
            ))}
          </tr>
        </thead>
        <tbody className="divide-y divide-slate-100">
          {rows.length === 0 && (
            <tr>
              <td colSpan={COLUMNS.length} className="px-3 py-8 text-center text-slate-400">
                No cities match the current filters.
              </td>
            </tr>
          )}
          {rows.map((r, i) => {
            const key = `${r.state}/${r.city_name}`
            const selected = key === selectedKey
            return (
              <tr
                key={key}
                onClick={() => onSelect(r)}
                className={`cursor-pointer ${selected ? 'bg-indigo-50' : 'hover:bg-slate-50'}`}
              >
                <td className="px-3 py-2 text-slate-400">{i + 1}</td>
                <td className="px-3 py-2">
                  <div className="font-semibold text-slate-900">{r.city_name}</div>
                  {r.headline && (
                    <div className="max-w-xs truncate text-[11px] text-slate-400" title={r.headline}>
                      {r.headline}
                    </div>
                  )}
                </td>
                <td className="px-3 py-2 text-slate-600">{r.state}</td>
                <td className="px-3 py-2">
                  <VerdictBadge verdict={r.verdict} />
                </td>
                <td className="px-3 py-2">
                  <div className="flex items-center gap-2">
                    <span className="w-10 font-medium tabular-nums text-slate-800">
                      {r.score != null ? Number(r.score).toFixed(1) : '—'}
                    </span>
                    <div className="h-1.5 w-16 overflow-hidden rounded-full bg-slate-200">
                      <div
                        className="h-full bg-indigo-500"
                        style={{ width: `${Math.min(100, Math.max(0, Number(r.score) || 0))}%` }}
                      />
                    </div>
                  </div>
                </td>
                <td className="px-3 py-2">
                  <span className="inline-flex items-center gap-1 tabular-nums text-slate-700">
                    {percent(r.confidence)}
                    {r.confidence_flag === 'flagged' && (
                      <span title="Confidence flagged" className="text-amber-500">
                        ⚠
                      </span>
                    )}
                  </span>
                </td>
                <td className="px-3 py-2 text-right tabular-nums text-slate-700">{money(r.max_price)}</td>
                <td className="px-3 py-2 text-right tabular-nums text-slate-700">{money(r.median_price)}</td>
                <td className="px-3 py-2">
                  {r.market_type ? <Pill tone="teal">{r.market_type}</Pill> : '—'}
                </td>
                <td className="px-3 py-2">
                  {r.regulation ? <Pill tone="indigo">{r.regulation}</Pill> : '—'}
                </td>
                <td className="px-3 py-2 whitespace-nowrap text-[11px] text-slate-500">
                  {dateTime(r.tested_at)}
                </td>
              </tr>
            )
          })}
        </tbody>
      </table>
    </div>
  )
}
