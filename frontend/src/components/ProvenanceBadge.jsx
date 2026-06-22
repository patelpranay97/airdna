import React from 'react'
import { StatusBadge } from './Badges.jsx'
import { isUrl } from '../format.js'

// Shows a status badge + the source. Renders the source as a link when it's a URL.
export default function ProvenanceBadge({ status, source }) {
  return (
    <div className="flex flex-col gap-0.5">
      <StatusBadge status={status} />
      {source ? (
        isUrl(source) ? (
          <a
            href={source}
            target="_blank"
            rel="noreferrer"
            className="text-[11px] text-indigo-600 underline decoration-dotted break-all hover:text-indigo-800"
            title={source}
          >
            {source.replace(/^https?:\/\//, '').slice(0, 48)}
            {source.replace(/^https?:\/\//, '').length > 48 ? '…' : ''}
          </a>
        ) : (
          <span className="text-[11px] text-slate-500 break-words" title={source}>
            {source}
          </span>
        )
      ) : null}
    </div>
  )
}
