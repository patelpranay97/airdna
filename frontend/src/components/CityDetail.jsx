import React, { useEffect, useState } from 'react'
import { api } from '../api.js'
import { VerdictBadge } from './Badges.jsx'
import ProvenanceBadge from './ProvenanceBadge.jsx'
import DealMath from './DealMath.jsx'
import ScoreBreakdown from './ScoreBreakdown.jsx'
import { money, percent, num, humanize, isUrl } from '../format.js'

function FieldValue({ value }) {
  if (value == null || value === '') return <span className="text-slate-400">—</span>
  if (Array.isArray(value)) {
    return (
      <ul className="list-disc space-y-0.5 pl-4">
        {value.map((item, i) => (
          <li key={i} className="text-slate-700">
            {isUrl(item) ? (
              <a href={item} target="_blank" rel="noreferrer" className="text-indigo-600 underline">
                {item}
              </a>
            ) : (
              String(item)
            )}
          </li>
        ))}
      </ul>
    )
  }
  if (typeof value === 'boolean') return <span>{value ? 'Yes' : 'No'}</span>
  if (typeof value === 'number') {
    // Heuristic: fractions <= 1 that aren't whole likely represent rates.
    if (value > 0 && value < 1) return <span className="tabular-nums">{percent(value)}</span>
    return <span className="tabular-nums">{num(value)}</span>
  }
  if (isUrl(value)) {
    return (
      <a href={value} target="_blank" rel="noreferrer" className="break-all text-indigo-600 underline">
        {value}
      </a>
    )
  }
  return <span className="text-slate-700">{String(value)}</span>
}

function Section({ title, children }) {
  return (
    <section className="space-y-2">
      <h3 className="text-[11px] font-bold uppercase tracking-wide text-slate-400">{title}</h3>
      {children}
    </section>
  )
}

function Comps({ field }) {
  if (!field) return null
  const prices = Array.isArray(field.value) ? field.value.map(Number).filter((n) => !Number.isNaN(n)) : []
  if (prices.length === 0) return <div className="text-sm text-slate-400">No comps available.</div>
  const max = Math.max(...prices)
  const min = Math.min(...prices)
  return (
    <div className="space-y-1.5 rounded-md border border-slate-200 bg-white p-3">
      {prices.map((p, i) => {
        const pct = max > 0 ? (p / max) * 100 : 0
        return (
          <div key={i} className="flex items-center gap-2 text-xs">
            <span className="w-20 text-right tabular-nums text-slate-600">{money(p)}</span>
            <div className="h-3 flex-1 overflow-hidden rounded bg-slate-100">
              <div className="h-full bg-teal-400" style={{ width: `${pct}%` }} />
            </div>
          </div>
        )
      })}
      <div className="pt-1 text-[11px] text-slate-400">
        Range {money(min)} – {money(max)} · {field.note || 'sampled for-sale listing prices'}
      </div>
    </div>
  )
}

export default function CityDetail({ city, onClose }) {
  const [detail, setDetail] = useState(null)
  const [loading, setLoading] = useState(false)
  const [error, setError] = useState(null)

  useEffect(() => {
    if (!city) return
    let cancelled = false
    setLoading(true)
    setError(null)
    setDetail(null)
    api
      .cityDetail(city.state, city.city_name)
      .then((d) => {
        if (!cancelled) setDetail(d)
      })
      .catch((e) => {
        if (!cancelled) setError(e.message || 'Failed to load detail')
      })
      .finally(() => {
        if (!cancelled) setLoading(false)
      })
    return () => {
      cancelled = true
    }
  }, [city])

  if (!city) return null

  const d = detail || city
  const data = detail?.data || {}
  const fields = data.fields || {}
  const conf = data.confidence || null
  const comps = fields.candidate_prices
  const median = fields.median_price?.value ?? d.median_price

  return (
    <div className="fixed inset-0 z-30 flex justify-end">
      <div className="absolute inset-0 bg-slate-900/40" onClick={onClose} />
      <div className="relative flex h-full w-full max-w-2xl flex-col overflow-y-auto bg-slate-50 shadow-2xl">
        {/* Header */}
        <div className="sticky top-0 z-10 flex items-start justify-between border-b border-slate-200 bg-white px-5 py-4">
          <div>
            <div className="flex items-center gap-2">
              <h2 className="text-xl font-bold text-slate-900">
                {d.city_name}, {d.state}
              </h2>
              <VerdictBadge verdict={d.verdict} />
            </div>
            <div className="mt-1 flex items-center gap-3 text-sm text-slate-500">
              <span>
                Score <span className="font-semibold text-slate-700">{Number(d.score).toFixed(1)}</span>
              </span>
              <span>
                Confidence{' '}
                <span className="font-semibold text-slate-700">{percent(d.confidence)}</span>
                {d.confidence_flag === 'flagged' && <span className="ml-1 text-amber-500">⚠</span>}
              </span>
            </div>
          </div>
          <button
            onClick={onClose}
            className="rounded-md p-1 text-slate-400 hover:bg-slate-100 hover:text-slate-700"
            aria-label="Close"
          >
            <svg className="h-6 w-6" fill="none" viewBox="0 0 24 24" stroke="currentColor">
              <path strokeLinecap="round" strokeLinejoin="round" strokeWidth={2} d="M6 18L18 6M6 6l12 12" />
            </svg>
          </button>
        </div>

        <div className="space-y-6 px-5 py-5">
          {d.headline && (
            <div className="rounded-lg border border-indigo-200 bg-indigo-50 p-4 text-base font-medium text-indigo-900">
              {d.headline}
            </div>
          )}

          {loading && <div className="text-sm text-slate-400">Loading details…</div>}
          {error && (
            <div className="rounded-md border border-rose-200 bg-rose-50 p-3 text-sm text-rose-700">
              {error}
            </div>
          )}

          {/* Data confidence */}
          <Section title="Data confidence">
            {d.verdict === 'INCOMPLETE' && (
              <div className="rounded-md border border-amber-300 bg-amber-50 p-3 text-sm font-semibold text-amber-800">
                Verdict not trustworthy — insufficient verified data.
              </div>
            )}
            {conf ? (
              <div className="space-y-2 rounded-md border border-slate-200 bg-white p-3 text-sm">
                <div className="flex flex-wrap gap-x-6 gap-y-1">
                  <span>
                    Score: <span className="font-semibold">{percent(conf.score)}</span>
                  </span>
                  <span>
                    Real fields:{' '}
                    <span className="font-semibold">
                      {conf.real_fields}/{conf.total_fields}
                    </span>
                  </span>
                  <span>
                    Trustworthy:{' '}
                    <span className="font-semibold">{conf.verdict_trustworthy ? 'Yes' : 'No'}</span>
                  </span>
                  <span>
                    Flagged: <span className="font-semibold">{conf.flagged ? 'Yes' : 'No'}</span>
                  </span>
                </div>
                {conf.missing_fields?.length > 0 && (
                  <div className="text-rose-600">
                    Missing: {conf.missing_fields.map(humanize).join(', ')}
                  </div>
                )}
                {conf.unverified_fields?.length > 0 && (
                  <div className="text-amber-600">
                    Unverified: {conf.unverified_fields.map(humanize).join(', ')}
                  </div>
                )}
                {conf.reasons?.length > 0 && (
                  <ul className="list-disc pl-5 text-slate-600">
                    {conf.reasons.map((r, i) => (
                      <li key={i}>{r}</li>
                    ))}
                  </ul>
                )}
              </div>
            ) : (
              !loading && <div className="text-sm text-slate-400">No confidence detail.</div>
            )}
          </Section>

          {/* Gathered fields */}
          {Object.keys(fields).length > 0 && (
            <Section title="Gathered fields">
              <div className="overflow-hidden rounded-md border border-slate-200 bg-white">
                <table className="min-w-full divide-y divide-slate-100 text-sm">
                  <thead className="bg-slate-50">
                    <tr className="text-[11px] uppercase tracking-wide text-slate-500">
                      <th className="px-3 py-1.5 text-left font-semibold">Field</th>
                      <th className="px-3 py-1.5 text-left font-semibold">Value</th>
                      <th className="px-3 py-1.5 text-left font-semibold">Provenance</th>
                    </tr>
                  </thead>
                  <tbody className="divide-y divide-slate-100 align-top">
                    {Object.entries(fields).map(([key, f]) => (
                      <tr key={key}>
                        <td className="whitespace-nowrap px-3 py-2 font-medium text-slate-700">
                          {humanize(key)}
                        </td>
                        <td className="px-3 py-2">
                          <FieldValue value={f?.value} />
                          {f?.note && (
                            <div className="mt-0.5 text-[11px] italic text-slate-400">{f.note}</div>
                          )}
                        </td>
                        <td className="px-3 py-2">
                          <ProvenanceBadge status={f?.status} source={f?.source} />
                        </td>
                      </tr>
                    ))}
                  </tbody>
                </table>
              </div>
            </Section>
          )}

          {/* Comps */}
          {comps && (
            <Section title="Comps (for-sale listings)">
              <Comps field={comps} />
              <div className="text-sm text-slate-600">
                Median list price: <span className="font-semibold">{money(median)}</span>
              </div>
            </Section>
          )}

          {/* Deal math */}
          <Section title="Deal math behind the verdict">
            <DealMath deal={data.deal} verdict={d.verdict} />
          </Section>

          {/* Score breakdown */}
          <Section title="Score breakdown">
            <ScoreBreakdown breakdown={data.score_breakdown} />
          </Section>
        </div>
      </div>
    </div>
  )
}
