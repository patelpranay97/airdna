import React, { useState } from 'react'
import { api } from '../api.js'

export default function RunButton({ onComplete }) {
  const [running, setRunning] = useState(false)
  const [error, setError] = useState(null)

  async function handleRun() {
    setRunning(true)
    setError(null)
    try {
      const result = await api.runNow()
      if (onComplete) await onComplete(result)
    } catch (e) {
      setError(e.message || 'Run failed')
    } finally {
      setRunning(false)
    }
  }

  return (
    <div className="flex flex-col items-end">
      <button
        type="button"
        onClick={handleRun}
        disabled={running}
        className="inline-flex items-center gap-2 rounded-md bg-indigo-600 px-3 py-1.5 text-sm font-semibold text-white shadow-sm hover:bg-indigo-700 disabled:cursor-not-allowed disabled:opacity-60"
      >
        {running && (
          <svg className="h-4 w-4 animate-spin" viewBox="0 0 24 24" fill="none">
            <circle className="opacity-25" cx="12" cy="12" r="10" stroke="currentColor" strokeWidth="4" />
            <path className="opacity-75" fill="currentColor" d="M4 12a8 8 0 018-8v4a4 4 0 00-4 4H4z" />
          </svg>
        )}
        {running ? 'Running…' : 'Run discovery now'}
      </button>
      {error && <span className="mt-1 text-[11px] text-rose-600">{error}</span>}
    </div>
  )
}
