const API_BASE = (import.meta.env.VITE_API_BASE_URL || '/api').replace(/\/$/, '')

async function fetchJSON(path, options = {}) {
  const res = await fetch(`${API_BASE}${path}`, {
    headers: { 'Content-Type': 'application/json', ...options.headers },
    ...options,
  })
  if (!res.ok) {
    throw new Error(`API error ${res.status}: ${await res.text()}`)
  }
  return res.json()
}

export const api = {
  getDashboard: () => fetchJSON('/intelligence/dashboard'),
  getReviewCandidates: (token) => fetchJSON('/review/candidates?status=pending_review&limit=500', {
    headers: { 'X-Review-Token': token },
  }),
  approveAllCandidates: (token, expectedCount) => fetchJSON('/review/approve-all', {
    method: 'POST',
    headers: { 'X-Review-Token': token },
    body: JSON.stringify({ confirm: true, expected_count: expectedCount }),
  }),
  getMembers: (params = {}) => {
    const qs = new URLSearchParams(params).toString()
    return fetchJSON(`/members${qs ? `?${qs}` : ''}`)
  },
  getMember: (id) => fetchJSON(`/members/${id}`),
  getTrades: (params = {}) => {
    const qs = new URLSearchParams(params).toString()
    return fetchJSON(`/trades${qs ? `?${qs}` : ''}`)
  },
  getRecentTrades: (days = 30) => fetchJSON(`/trades/recent/${days}`),
  getCompanies: () => fetchJSON('/companies'),
  getCompany: (ticker) => fetchJSON(`/companies/${ticker}`),
  getAlerts: () => fetchJSON('/intelligence/alerts'),
  analyzeTiming: (tradeId) => fetchJSON('/intelligence/analyze-timing', {
    method: 'POST', body: JSON.stringify({ trade_id: tradeId }),
  }),
  getExposure: (memberId) => fetchJSON(`/intelligence/exposure/${memberId}`, { method: 'POST' }),
  research: (query) => fetchJSON('/intelligence/research', {
    method: 'POST', body: JSON.stringify({ query }),
  }),
}
