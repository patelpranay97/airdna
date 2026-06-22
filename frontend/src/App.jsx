import React, { useCallback, useEffect, useMemo, useState } from 'react'
import { api } from './api.js'
import Header from './components/Header.jsx'
import Filters from './components/Filters.jsx'
import CityTable from './components/CityTable.jsx'
import CityDetail from './components/CityDetail.jsx'
import RecentRuns from './components/RecentRuns.jsx'
import SettingsPanel from './components/SettingsPanel.jsx'

const DEFAULT_FILTERS = { passOnly: false, state: '', minScore: 0, confidence: '' }

function Toast({ toast, onDismiss }) {
  if (!toast) return null
  const tone = toast.type === 'error' ? 'border-rose-300 bg-rose-50 text-rose-800' : 'border-emerald-300 bg-emerald-50 text-emerald-800'
  return (
    <div className={`fixed bottom-4 right-4 z-40 max-w-sm rounded-lg border px-4 py-3 text-sm shadow-lg ${tone}`}>
      <div className="flex items-start justify-between gap-3">
        <span>{toast.message}</span>
        <button onClick={onDismiss} className="text-current opacity-60 hover:opacity-100">
          ✕
        </button>
      </div>
    </div>
  )
}

export default function App() {
  const [view, setView] = useState('dashboard')
  const [health, setHealth] = useState(null)
  const [spend, setSpend] = useState(null)
  const [results, setResults] = useState([])
  const [runs, setRuns] = useState([])
  const [loading, setLoading] = useState(true)
  const [error, setError] = useState(null)
  const [selected, setSelected] = useState(null)
  const [toast, setToast] = useState(null)

  const [filters, setFilters] = useState(DEFAULT_FILTERS)
  const [sort, setSort] = useState({ key: 'score', dir: 'desc' })

  const showToast = useCallback((message, type = 'success') => {
    setToast({ message, type })
    setTimeout(() => setToast(null), 6000)
  }, [])

  const loadCore = useCallback(async () => {
    try {
      const [resultsData, spendData, runsData] = await Promise.all([
        api.results().catch(() => []),
        api.spend().catch(() => null),
        api.runs().catch(() => []),
      ])
      setResults(Array.isArray(resultsData) ? resultsData : [])
      setSpend(spendData)
      setRuns(Array.isArray(runsData) ? runsData : [])
    } catch (e) {
      setError(e.message || 'Failed to load data')
    }
  }, [])

  useEffect(() => {
    let cancelled = false
    async function init() {
      setLoading(true)
      setError(null)
      const healthData = await api.health().catch((e) => {
        if (!cancelled) setError(`Backend unreachable: ${e.message}`)
        return null
      })
      if (!cancelled) setHealth(healthData)
      await loadCore()
      if (!cancelled) setLoading(false)
    }
    init()
    return () => {
      cancelled = true
    }
  }, [loadCore])

  const handleRunComplete = useCallback(
    async (result) => {
      await loadCore()
      if (result) {
        showToast(
          `Run ${result.run_id ?? ''} ${result.status}: ${result.candidates} candidates · ${result.tested} tested · ${result.passed} passed${
            result.paused ? ' · PAUSED (budget)' : ''
          }`,
          'success',
        )
      }
    },
    [loadCore, showToast],
  )

  const states = useMemo(
    () => [...new Set(results.map((r) => r.state).filter(Boolean))].sort(),
    [results],
  )

  const filtered = useMemo(() => {
    let rows = results.filter((r) => {
      if (filters.passOnly && r.verdict !== 'PASS') return false
      if (filters.state && r.state !== filters.state) return false
      if (filters.minScore > 0 && (Number(r.score) || 0) < filters.minScore) return false
      if (filters.confidence && r.confidence_flag !== filters.confidence) return false
      return true
    })
    const { key, dir } = sort
    const mult = dir === 'asc' ? 1 : -1
    rows = [...rows].sort((a, b) => {
      const av = a[key]
      const bv = b[key]
      if (av == null && bv == null) return 0
      if (av == null) return 1
      if (bv == null) return -1
      if (typeof av === 'number' && typeof bv === 'number') return (av - bv) * mult
      return String(av).localeCompare(String(bv)) * mult
    })
    return rows
  }, [results, filters, sort])

  function handleSort(key) {
    setSort((prev) =>
      prev.key === key
        ? { key, dir: prev.dir === 'asc' ? 'desc' : 'asc' }
        : { key, dir: key === 'city_name' || key === 'state' ? 'asc' : 'desc' },
    )
  }

  return (
    <div className="min-h-full">
      <Header
        health={health}
        spend={spend}
        onRunComplete={handleRunComplete}
        view={view}
        onChangeView={setView}
      />

      {view === 'settings' ? (
        <SettingsPanel />
      ) : (
        <main className="mx-auto max-w-[1400px] space-y-4 px-4 py-5">
          {error && (
            <div className="rounded-md border border-rose-200 bg-rose-50 p-3 text-sm text-rose-700">
              {error}
            </div>
          )}

          {loading ? (
            <div className="py-16 text-center text-slate-400">Loading dashboard…</div>
          ) : (
            <>
              <Filters
                filters={filters}
                setFilters={setFilters}
                states={states}
                count={filtered.length}
                total={results.length}
              />

              <CityTable
                rows={filtered}
                sort={sort}
                onSort={handleSort}
                onSelect={setSelected}
                selectedKey={selected ? `${selected.state}/${selected.city_name}` : null}
              />

              <RecentRuns runs={runs} />
            </>
          )}
        </main>
      )}

      {selected && <CityDetail city={selected} onClose={() => setSelected(null)} />}
      <Toast toast={toast} onDismiss={() => setToast(null)} />
    </div>
  )
}
