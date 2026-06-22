import React from 'react'
import SpendWidget from './SpendWidget.jsx'
import RunButton from './RunButton.jsx'

function MockDataBadge({ health }) {
  const modes = health?.source_modes || {}
  const entries = Object.entries(modes)
  const anyMock = entries.some(([, v]) => v === 'mock')
  return (
    <div className="flex items-center gap-2">
      <span
        className={`inline-flex items-center rounded px-2 py-0.5 text-xs font-bold uppercase tracking-wide ring-1 ring-inset ${
          anyMock
            ? 'bg-amber-100 text-amber-800 ring-amber-600/30'
            : 'bg-emerald-100 text-emerald-800 ring-emerald-600/30'
        }`}
        title="Data source modes"
      >
        {anyMock ? 'Mock data' : 'Live data'}
      </span>
      {entries.length > 0 && (
        <div className="hidden gap-1 md:flex">
          {entries.map(([src, mode]) => (
            <span
              key={src}
              className={`rounded px-1.5 py-0.5 text-[10px] font-medium ${
                mode === 'mock' ? 'bg-amber-50 text-amber-700' : 'bg-emerald-50 text-emerald-700'
              }`}
              title={`${src}: ${mode}`}
            >
              {src}:{mode}
            </span>
          ))}
        </div>
      )}
    </div>
  )
}

export default function Header({ health, spend, onRunComplete, onOpenSettings, view, onChangeView }) {
  return (
    <header className="sticky top-0 z-20 border-b border-slate-200 bg-white/95 backdrop-blur">
      <div className="mx-auto flex max-w-[1400px] flex-wrap items-center gap-4 px-4 py-3">
        <div className="flex items-center gap-3">
          <div className="flex h-8 w-8 items-center justify-center rounded-md bg-indigo-600 text-sm font-bold text-white">
            STR
          </div>
          <div>
            <h1 className="text-lg font-bold leading-tight text-slate-900">STR Discovery Engine</h1>
            <p className="text-[11px] text-slate-400">Short-term rental market discovery</p>
          </div>
        </div>

        <div className="hidden lg:block">
          <MockDataBadge health={health} />
        </div>

        <nav className="ml-auto flex items-center gap-1 text-sm">
          <button
            onClick={() => onChangeView('dashboard')}
            className={`rounded px-3 py-1.5 font-medium ${
              view === 'dashboard' ? 'bg-slate-900 text-white' : 'text-slate-600 hover:bg-slate-100'
            }`}
          >
            Dashboard
          </button>
          <button
            onClick={() => onChangeView('settings')}
            className={`rounded px-3 py-1.5 font-medium ${
              view === 'settings' ? 'bg-slate-900 text-white' : 'text-slate-600 hover:bg-slate-100'
            }`}
          >
            Settings
          </button>
        </nav>

        <div className="flex items-center gap-4">
          <SpendWidget spend={spend} />
          <RunButton onComplete={onRunComplete} />
        </div>

        <div className="w-full lg:hidden">
          <MockDataBadge health={health} />
        </div>
      </div>
    </header>
  )
}
