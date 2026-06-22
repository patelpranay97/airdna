import React, { useEffect, useState } from 'react'
import { api } from '../api.js'
import { humanize } from '../format.js'

// Section keys we expect from /api/settings.
const SECTIONS = [
  { key: 'prefilter', label: 'Prefilter thresholds' },
  { key: 'scoring_weights', label: 'Scoring weights' },
  { key: 'deal_model', label: 'Deal model' },
  { key: 'market_model', label: 'Market model' },
]

function FieldInput({ name, value, onChange }) {
  const isBool = typeof value === 'boolean'
  return (
    <label className="flex flex-col gap-1">
      <span className="text-[11px] font-medium text-slate-500">{humanize(name)}</span>
      {isBool ? (
        <select
          value={value ? 'true' : 'false'}
          onChange={(e) => onChange(e.target.value === 'true')}
          className="rounded-md border border-slate-300 px-2 py-1 text-sm focus:border-indigo-500 focus:outline-none focus:ring-1 focus:ring-indigo-500"
        >
          <option value="true">true</option>
          <option value="false">false</option>
        </select>
      ) : (
        <input
          type="number"
          step="any"
          value={value ?? ''}
          onChange={(e) => onChange(e.target.value === '' ? '' : Number(e.target.value))}
          className="rounded-md border border-slate-300 px-2 py-1 text-sm tabular-nums focus:border-indigo-500 focus:outline-none focus:ring-1 focus:ring-indigo-500"
        />
      )}
    </label>
  )
}

export default function SettingsPanel() {
  const [settings, setSettings] = useState(null)
  const [loading, setLoading] = useState(true)
  const [saving, setSaving] = useState(false)
  const [error, setError] = useState(null)
  const [success, setSuccess] = useState(false)

  async function load() {
    setLoading(true)
    setError(null)
    try {
      const s = await api.settings()
      setSettings(s)
    } catch (e) {
      setError(e.message || 'Failed to load settings')
    } finally {
      setLoading(false)
    }
  }

  useEffect(() => {
    load()
  }, [])

  function updateField(section, name, value) {
    setSuccess(false)
    setSettings((prev) => ({
      ...prev,
      [section]: { ...prev[section], [name]: value },
    }))
  }

  async function handleSave() {
    setSaving(true)
    setError(null)
    setSuccess(false)
    try {
      const body = {}
      for (const { key } of SECTIONS) {
        if (settings[key]) body[key] = settings[key]
      }
      const updated = await api.updateSettings(body)
      setSettings(updated)
      setSuccess(true)
    } catch (e) {
      setError(e.message || 'Failed to save settings')
    } finally {
      setSaving(false)
    }
  }

  if (loading) return <div className="p-6 text-sm text-slate-400">Loading settings…</div>
  if (error && !settings)
    return (
      <div className="m-6 rounded-md border border-rose-200 bg-rose-50 p-4 text-sm text-rose-700">
        {error}
      </div>
    )
  if (!settings) return null

  return (
    <div className="mx-auto max-w-[1400px] space-y-5 px-4 py-6">
      <div className="flex items-center justify-between">
        <div>
          <h2 className="text-lg font-bold text-slate-900">Settings</h2>
          <p className="text-sm text-slate-500">
            Configure prefilter, scoring weights, deal model and market model.
          </p>
        </div>
        <div className="flex items-center gap-3">
          {success && (
            <span className="rounded-md bg-emerald-100 px-3 py-1 text-sm font-medium text-emerald-800">
              Settings saved
            </span>
          )}
          {error && <span className="text-sm text-rose-600">{error}</span>}
          <button
            onClick={load}
            className="rounded-md border border-slate-300 px-3 py-1.5 text-sm text-slate-600 hover:bg-slate-50"
          >
            Reload
          </button>
          <button
            onClick={handleSave}
            disabled={saving}
            className="rounded-md bg-indigo-600 px-4 py-1.5 text-sm font-semibold text-white hover:bg-indigo-700 disabled:opacity-60"
          >
            {saving ? 'Saving…' : 'Save changes'}
          </button>
        </div>
      </div>

      <div className="grid grid-cols-1 gap-5 lg:grid-cols-2">
        {SECTIONS.map(({ key, label }) => {
          const section = settings[key]
          if (!section || typeof section !== 'object') return null
          return (
            <div key={key} className="rounded-lg border border-slate-200 bg-white p-4">
              <h3 className="mb-3 text-sm font-bold text-slate-800">{label}</h3>
              <div className="grid grid-cols-2 gap-3 sm:grid-cols-3">
                {Object.entries(section).map(([name, value]) => (
                  <FieldInput
                    key={name}
                    name={name}
                    value={value}
                    onChange={(v) => updateField(key, name, v)}
                  />
                ))}
              </div>
            </div>
          )
        })}
      </div>
    </div>
  )
}
