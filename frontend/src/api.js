// Thin fetch wrapper for the STR Discovery Engine backend.
// All calls use relative /api/* URLs; the Vite dev server proxies them to
// http://localhost:8000 (see vite.config.js).

const BASE = '/api'

async function request(path, options = {}) {
  const res = await fetch(`${BASE}${path}`, {
    headers: { 'Content-Type': 'application/json' },
    ...options,
  })
  if (!res.ok) {
    let detail = ''
    try {
      detail = await res.text()
    } catch {
      // ignore
    }
    throw new Error(`HTTP ${res.status} ${res.statusText}${detail ? `: ${detail}` : ''}`)
  }
  if (res.status === 204) return null
  return res.json()
}

export const api = {
  health: () => request('/health'),
  spend: () => request('/spend'),
  results: () => request('/results'),
  cityDetail: (state, city) =>
    request(`/results/${encodeURIComponent(state)}/${encodeURIComponent(city)}`),
  runNow: () => request('/run', { method: 'POST' }),
  runs: () => request('/runs'),
  settings: () => request('/settings'),
  updateSettings: (body) =>
    request('/settings', { method: 'PUT', body: JSON.stringify(body) }),
}

export default api
