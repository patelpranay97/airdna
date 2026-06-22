import React from 'react'

export default function Filters({ filters, setFilters, states, count, total }) {
  function update(patch) {
    setFilters((f) => ({ ...f, ...patch }))
  }

  return (
    <div className="flex flex-wrap items-end gap-4 rounded-lg border border-slate-200 bg-white p-3">
      <label className="flex cursor-pointer items-center gap-2 text-sm">
        <input
          type="checkbox"
          checked={filters.passOnly}
          onChange={(e) => update({ passOnly: e.target.checked })}
          className="h-4 w-4 rounded border-slate-300 text-indigo-600 focus:ring-indigo-500"
        />
        <span className="font-medium text-slate-700">PASS only</span>
      </label>

      <div className="flex flex-col gap-1">
        <span className="text-[11px] font-medium uppercase tracking-wide text-slate-400">State</span>
        <select
          value={filters.state}
          onChange={(e) => update({ state: e.target.value })}
          className="rounded-md border border-slate-300 px-2 py-1 text-sm focus:border-indigo-500 focus:outline-none focus:ring-1 focus:ring-indigo-500"
        >
          <option value="">All states</option>
          {states.map((s) => (
            <option key={s} value={s}>
              {s}
            </option>
          ))}
        </select>
      </div>

      <div className="flex flex-col gap-1">
        <span className="text-[11px] font-medium uppercase tracking-wide text-slate-400">
          Min score: {filters.minScore}
        </span>
        <input
          type="range"
          min="0"
          max="100"
          step="1"
          value={filters.minScore}
          onChange={(e) => update({ minScore: Number(e.target.value) })}
          className="w-40 accent-indigo-600"
        />
      </div>

      <div className="flex flex-col gap-1">
        <span className="text-[11px] font-medium uppercase tracking-wide text-slate-400">Confidence</span>
        <select
          value={filters.confidence}
          onChange={(e) => update({ confidence: e.target.value })}
          className="rounded-md border border-slate-300 px-2 py-1 text-sm focus:border-indigo-500 focus:outline-none focus:ring-1 focus:ring-indigo-500"
        >
          <option value="">All</option>
          <option value="clean">Clean only</option>
          <option value="flagged">Flagged only</option>
        </select>
      </div>

      <button
        onClick={() =>
          setFilters({ passOnly: false, state: '', minScore: 0, confidence: '' })
        }
        className="rounded-md border border-slate-300 px-3 py-1 text-sm text-slate-600 hover:bg-slate-50"
      >
        Reset
      </button>

      <div className="ml-auto text-sm text-slate-500">
        Showing <span className="font-semibold text-slate-700">{count}</span> of {total}
      </div>
    </div>
  )
}
