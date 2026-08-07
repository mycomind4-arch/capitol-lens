const API_BASE = '/api'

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
  // Dashboard
  getDashboard: () => fetchJSON('/intelligence/dashboard'),

  // Members
  getMembers: (params = {}) => {
    const qs = new URLSearchParams(params).toString()
    return fetchJSON(`/members${qs ? `?${qs}` : ''}`)
  },
  getMember: (id) => fetchJSON(`/members/${id}`),

  // Trades
  getTrades: (params = {}) => {
    const qs = new URLSearchParams(params).toString()
    return fetchJSON(`/trades${qs ? `?${qs}` : ''}`)
  },
  getRecentTrades: (days = 30) => fetchJSON(`/trades/recent/${days}`),

  // Companies
  getCompanies: () => fetchJSON('/companies'),
  getCompany: (ticker) => fetchJSON(`/companies/${ticker}`),

  // Intelligence
  getAlerts: () => fetchJSON('/intelligence/alerts'),
  analyzeTiming: (tradeId) =>
    fetchJSON('/intelligence/analyze-timing', {
      method: 'POST',
      body: JSON.stringify({ trade_id: tradeId }),
    }),
  getExposure: (memberId) =>
    fetchJSON(`/intelligence/exposure/${memberId}`, { method: 'POST' }),
  research: (query) =>
    fetchJSON('/intelligence/research', {
      method: 'POST',
      body: JSON.stringify({ query }),
    }),
}
