import { useState, useEffect } from 'react'
import { Brain, AlertTriangle, Search, Sparkles, ShieldAlert } from 'lucide-react'
import { Link } from 'react-router-dom'
import { api } from '../api/client'
import { getTransactionDisplay } from '../utils/transactions'

function scoreClass(score) {
  if (score >= 75) return 'score-high'
  if (score >= 50) return 'score-medium'
  return 'score-low'
}

export default function IntelligenceView() {
  const [alerts, setAlerts] = useState([])
  const [query, setQuery] = useState('')
  const [researchResult, setResearchResult] = useState(null)
  const [loading, setLoading] = useState(true)
  const [researching, setResearching] = useState(false)

  useEffect(() => {
    api.getAlerts()
      .then((data) => setAlerts(Array.isArray(data) ? data : []))
      .catch(() => setAlerts([]))
      .finally(() => setLoading(false))
  }, [])

  const handleResearch = (e) => {
    e.preventDefault()
    if (!query.trim()) return
    setResearching(true)
    api.research(query)
      .then((data) => setResearchResult(data))
      .catch((err) => setResearchResult({ error: err.message }))
      .finally(() => setResearching(false))
  }

  return (
    <div className="space-y-6 animate-fade-in">
      <div>
        <h1 className="text-2xl font-bold text-slate-900 flex items-center gap-2">
          <Brain className="w-6 h-6 text-purple-600" />
          Intelligence Center
        </h1>
        <p className="text-sm text-slate-500 mt-1">
          AI-flagged anomalies in congressional trading patterns. These are statistical observations,
          not accusations.
        </p>
      </div>

      {/* Research bar */}
      <div className="bg-white rounded-xl border border-slate-200 shadow-sm p-5">
        <form onSubmit={handleResearch} className="flex gap-3">
          <div className="flex-1 relative">
            <Search className="absolute left-3 top-1/2 -translate-y-1/2 w-4 h-4 text-slate-400" />
            <input
              type="text"
              placeholder="Ask: 'Show me semiconductor trades before CHIPS Act votes'"
              value={query}
              onChange={(e) => setQuery(e.target.value)}
              className="w-full pl-9 pr-3 py-2.5 rounded-lg border border-slate-200 text-sm focus:ring-2 focus:ring-purple-500 focus:border-transparent"
            />
          </div>
          <button
            type="submit"
            disabled={researching}
            className="px-4 py-2.5 rounded-lg bg-purple-600 text-white text-sm font-medium hover:bg-purple-700 disabled:opacity-50 flex items-center gap-2"
          >
            <Sparkles className="w-4 h-4" />
            {researching ? 'Searching...' : 'Research'}
          </button>
        </form>

        {researchResult && (
          <div className="mt-4 p-4 rounded-lg bg-purple-50 border border-purple-200">
            {researchResult.error ? (
              <p className="text-sm text-rose-600">{researchResult.error}</p>
            ) : (
              <div className="space-y-2">
                <div className="flex gap-4 text-sm">
                  <div>
                    <span className="text-slate-400">Transactions: </span>
                    <span className="font-bold">{researchResult.count || 0}</span>
                  </div>
                  <div>
                    <span className="text-slate-400">Members: </span>
                    <span className="font-bold">{researchResult.member_count || 0}</span>
                  </div>
                </div>
                {researchResult.summary && (
                  <p className="text-sm text-slate-700 leading-relaxed">{researchResult.summary}</p>
                )}
                {researchResult.trades && researchResult.trades.length > 0 && (
                  <div className="mt-2 space-y-1">
                    {researchResult.trades.slice(0, 10).map((t, i) => {
                      const transaction = getTransactionDisplay(t.transaction_type)
                      return <div key={i} className="text-xs text-slate-600 flex items-center gap-2">
                        <span className={`px-1.5 py-0.5 rounded font-bold ${
                          transaction.className
                        }`}>
                          {transaction.label}
                        </span>
                        <span className="font-semibold">{t.ticker}</span>
                        <span className="text-slate-400">{t.member_name}</span>
                        <span className="text-slate-400">{t.transaction_date}</span>
                      </div>
                    })}
                  </div>
                )}
              </div>
            )}
          </div>
        )}
      </div>

      {/* Alerts list */}
      <div className="bg-white rounded-xl border border-slate-200 shadow-sm">
        <div className="px-5 py-4 border-b border-slate-100">
          <h2 className="font-bold text-slate-800 flex items-center gap-2">
            <ShieldAlert className="w-4 h-4 text-amber-500" />
            Anomaly Alerts ({alerts.length})
          </h2>
        </div>
        <div className="px-3 py-2">
          {loading ? (
            <div className="py-8 text-center text-slate-400 animate-pulse">Loading alerts...</div>
          ) : alerts.length === 0 ? (
            <div className="py-8 text-center text-sm text-slate-400">
              No anomalies detected. Run the seed script and analysis to generate alerts.
            </div>
          ) : (
            alerts.map((a) => (
              <div key={a.id} className="flex items-start gap-3 py-3 px-3 rounded-lg border border-slate-100 hover:bg-slate-50">
                <div className={`px-2.5 py-1 rounded-lg text-sm font-bold ${scoreClass(a.pattern_score)} flex-shrink-0`}>
                  {a.pattern_score}
                </div>
                <div className="min-w-0 flex-1">
                  <div className="flex items-center gap-2">
                    <span className="font-medium text-sm text-slate-800">{a.alert_type}</span>
                    {a.member_name && (
                      <Link to={`/app/member/${a.member_id}`} className="text-xs text-blue-600 hover:underline">
                        {a.member_name}
                      </Link>
                    )}
                  </div>
                  <p className="text-xs text-slate-500 mt-1">{a.description}</p>
                  {a.factors && (
                    <div className="mt-2 flex flex-wrap gap-1.5">
                      {a.factors.map((f, i) => (
                        <span key={i} className="px-1.5 py-0.5 rounded bg-slate-100 text-xs text-slate-600">
                          {f}
                        </span>
                      ))}
                    </div>
                  )}
                </div>
                <span className="text-xs text-slate-400 flex-shrink-0">{a.created_date}</span>
              </div>
            ))
          )}
        </div>
      </div>
    </div>
  )
}
