import React from 'react'
import { money, percent } from '../format.js'

function Row({ label, value, tone = 'default', strong = false }) {
  const toneCls =
    tone === 'negative'
      ? 'text-rose-600'
      : tone === 'positive'
      ? 'text-emerald-700'
      : 'text-slate-700'
  return (
    <div
      className={`flex items-center justify-between px-3 py-1.5 text-sm ${
        strong ? 'bg-slate-50 font-semibold' : ''
      }`}
    >
      <span className="text-slate-600">{label}</span>
      <span className={`tabular-nums ${toneCls} ${strong ? 'font-semibold' : ''}`}>{value}</span>
    </div>
  )
}

export default function DealMath({ deal, verdict }) {
  if (!deal) {
    return (
      <div className="rounded-md border border-amber-200 bg-amber-50 p-4 text-sm text-amber-800">
        No deal computed — data incomplete.
        {verdict ? ` (verdict: ${verdict})` : ''}
      </div>
    )
  }

  const monthlyNet = deal.monthly_net_cash_flow
  const threshold = deal.one_pct_threshold
  const passes = deal.passes_one_pct

  return (
    <div className="space-y-3">
      <div className="overflow-hidden rounded-md border border-slate-200">
        <div className="bg-slate-100 px-3 py-1.5 text-[11px] font-bold uppercase tracking-wide text-slate-500">
          Income
        </div>
        <div className="divide-y divide-slate-100">
          <Row label="Annual rental income" value={money(deal.annual_rental_income)} />
          <Row label="Total annual gross income" value={money(deal.total_annual_gross_income)} />
          <Row label="Total monthly gross income" value={money(deal.total_monthly_gross_income)} />
        </div>
      </div>

      <div className="overflow-hidden rounded-md border border-slate-200">
        <div className="bg-slate-100 px-3 py-1.5 text-[11px] font-bold uppercase tracking-wide text-slate-500">
          Monthly expenses
        </div>
        <div className="divide-y divide-slate-100">
          <Row label="Mortgage" value={money(-Math.abs(deal.mortgage || 0))} tone="negative" />
          {deal.private_loan != null && (
            <Row label="Private loan" value={money(-Math.abs(deal.private_loan || 0))} tone="negative" />
          )}
          <Row label="Insurance" value={money(-Math.abs(deal.insurance || 0))} tone="negative" />
          <Row label="Property tax" value={money(-Math.abs(deal.property_tax || 0))} tone="negative" />
          <Row label="Cleaning" value={money(-Math.abs(deal.cleaning || 0))} tone="negative" />
          <Row label="Utilities" value={money(-Math.abs(deal.utilities || 0))} tone="negative" />
          <Row label="Lawn / snow" value={money(-Math.abs(deal.lawn_snow || 0))} tone="negative" />
          <Row label="Consumables" value={money(-Math.abs(deal.consumables || 0))} tone="negative" />
          <Row label="Maintenance" value={money(-Math.abs(deal.maintenance || 0))} tone="negative" />
          <Row
            label="Total monthly expenses"
            value={money(-Math.abs(deal.total_monthly_expenses || 0))}
            tone="negative"
            strong
          />
        </div>
      </div>

      <div className="overflow-hidden rounded-md border border-slate-200">
        <div className="bg-slate-100 px-3 py-1.5 text-[11px] font-bold uppercase tracking-wide text-slate-500">
          Returns
        </div>
        <div className="divide-y divide-slate-100">
          <Row
            label="Monthly net cash flow"
            value={money(monthlyNet)}
            tone={Number(monthlyNet) >= 0 ? 'positive' : 'negative'}
            strong
          />
          <Row
            label="Annual net cash flow"
            value={money(deal.total_annual_net_cash_flow)}
            tone={Number(deal.total_annual_net_cash_flow) >= 0 ? 'positive' : 'negative'}
          />
          <Row label="ROI" value={percent(deal.roi)} />
          <Row label="Cash-on-cash" value={percent(deal.cash_on_cash)} />
          <Row label="Equity" value={money(deal.equity)} />
          {deal.refi_monthly_cash_flow != null && (
            <Row label="Refi monthly cash flow" value={money(deal.refi_monthly_cash_flow)} />
          )}
          {deal.refi_cash_on_cash != null && (
            <Row label="Refi cash-on-cash" value={percent(deal.refi_cash_on_cash)} />
          )}
          {deal.money_left_in_deal != null && (
            <Row label="Money left in deal" value={money(deal.money_left_in_deal)} />
          )}
        </div>
      </div>

      <div
        className={`rounded-md border p-3 ${
          passes ? 'border-emerald-200 bg-emerald-50' : 'border-rose-200 bg-rose-50'
        }`}
      >
        <div className="flex items-center justify-between text-sm">
          <span className="font-semibold text-slate-700">1% rule</span>
          <span
            className={`rounded px-2 py-0.5 text-xs font-bold uppercase ${
              passes ? 'bg-emerald-600 text-white' : 'bg-rose-600 text-white'
            }`}
          >
            {passes ? 'Passes' : 'Fails'}
          </span>
        </div>
        <div className="mt-2 grid grid-cols-2 gap-2 text-xs text-slate-600">
          <div>
            Threshold (monthly): <span className="font-semibold tabular-nums">{money(threshold)}</span>
          </div>
          <div>
            Monthly net: <span className="font-semibold tabular-nums">{money(monthlyNet)}</span>
          </div>
          {deal.one_pct_ratio != null && (
            <div>
              1% ratio:{' '}
              <span className="font-semibold tabular-nums">
                {percent(deal.one_pct_ratio)}
              </span>
            </div>
          )}
        </div>
      </div>
    </div>
  )
}
