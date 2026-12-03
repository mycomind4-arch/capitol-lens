import { useState, useEffect } from 'react'
import { useParams, Link } from 'react-router-dom'
import {
  TrendingUp,
  TrendingDown,
  Building2,
  Calendar,
  ChevronRight,
  Brain,
} from 'lucide-react'
import {
  PieChart,
  Pie,
  Cell,
  Tooltip,
  ResponsiveContainer,
  Legend,
} from 'recharts'
import { api } from '../api/client'
import { getTransactionDisplay } from '../utils/transactions'

const SECTOR_COLORS = {
  Defense: '#1e40af',
  Energy: '#d97706',
  Healthcare: '#059669',
  Technology: '#7c3aed',
  Finance: '#dc2626',
  Consumer: '#0891b2',
  Industrial: '#4b5563',
  Other: '#9ca3af',
}

function partyBadgeClass(party) {
  if (!party) return 'badge-independent'
  const p = party.toLowerCase()
  if (p.startsWith('r')) return 'badge-republican'
  if (p.startsWith('d')) return 'badge-democrat'
  return 'badge-independent'
}

export default function MemberProfile() {
  const { memberId } = useParams()
  const [member, setMember] = useState(null)
  const [exposure, setExposure] = useState(null)
  const [loading, setLoading] = useState(true)
  const [error, setError] = useState(null)

  useEffect(() => {
    Promise.all([
      api.getMember(memberId).catch(() => null),
      api.getExposure(memberId).catch(() => null),
    ])
      .then(([m, e]) => {
        setMember(m)
        setExposure(e)
      })
      .catch((e) => setError(e.message))
      .finally(() => setLoading(false))
  }, [memberId])

  if (loading) {
    return <div className="text-center text-slate-400 py-12 animate-pulse">Loading member profile...</div>
  }

  if (!member) {
    return (
      <div className="text-center py-12">
        <p className="text-slate-500">Member not found.</p>
        <Link to="/app" className="text-blue-600 text-sm hover:underline mt-2 inline-block">
          ← Back to dashboard
        </Link>
      </div>
    )
  }

  const trades = member.trades || []
  const committees = member.committee_assignments
    ? (typeof member.committee_assignments === 'string'
        ? JSON.parse(member.committee_assignments || '[]')
        : member.committee_assignments)
    : []
  const exposureData = exposure?.portfolio_exposure
    ? Object.entries(exposure.portfolio_exposure).map(([name, value]) => ({ name, value }))
    : []

  return (
    <div className="space-y-6 animate-fade-in">
      {/* Member header */}
      <div className="bg-white rounded-xl border border-slate-200 shadow-sm p-6">
        <div className="flex items-start justify-between">
          <div>
            <h1 className="text-2xl font-bold text-slate-900">{member.name}</h1>
            <div className="flex items-center gap-3 mt-1">
              <span className={`px-2 py-0.5 rounded text-xs font-bold border ${partyBadgeClass(member.party)}`}>
                {member.party || 'Independent'}
              </span>
              <span className="text-sm text-slate-500">
                {member.state} · {member.chamber}
              </span>
            </div>
          </div>
          <div className="text-right">
            <div className="text-xs text-slate-400">Bio ID</div>
            <div className="text-sm font-mono text-slate-600">{member.bio_id || '—'}</div>
          </div>
        </div>

        {/* Committees */}
        {committees.length > 0 && (
          <div className="mt-4 pt-4 border-t border-slate-100">
            <div className="text-xs font-medium text-slate-400 mb-2">COMMITTEE ASSIGNMENTS</div>
            <div className="flex flex-wrap gap-2">
              {committees.map((c, i) => (
                <span key={i} className="px-2.5 py-1 rounded-lg bg-slate-100 text-sm text-slate-700">
                  {typeof c === 'string' ? c : c.name || c}
                </span>
              ))}
            </div>
          </div>
        )}
      </div>

      <div className="grid lg:grid-cols-2 gap-6">
        {/* Trade history */}
        <div className="bg-white rounded-xl border border-slate-200 shadow-sm">
          <div className="px-5 py-4 border-b border-slate-100">
            <h2 className="font-bold text-slate-800">Recent Trades</h2>
          </div>
          <div className="px-3 py-2">
            {trades.length > 0 ? (
              trades.map((t) => {
                const transaction = getTransactionDisplay(t.transaction_type)
                return (
                  <div key={t.id} className="flex items-center gap-3 py-2.5 px-3 rounded-lg hover:bg-slate-50">
                    <div className={`px-2 py-0.5 rounded text-xs font-bold border ${
                      transaction.className
                    }`}>
                      {transaction.label}
                    </div>
                    <div className="flex-1 min-w-0">
                      <div className="font-semibold text-sm">{t.ticker}</div>
                      <div className="text-xs text-slate-400">{t.transaction_date}</div>
                    </div>
                    <div className="text-sm text-slate-600">
                      {t.amount_low ? `$${(t.amount_low / 1000).toFixed(0)}k` : '—'}
                      {t.amount_high ? `–$${(t.amount_high / 1000).toFixed(0)}k` : ''}
                    </div>
                    {transaction.side === 'buy'
                      ? <TrendingUp className="w-4 h-4 text-emerald-500" />
                      : transaction.side === 'sell' ? <TrendingDown className="w-4 h-4 text-rose-500" /> : null}
                  </div>
                )
              })
            ) : (
              <div className="py-8 text-center text-sm text-slate-400">No trades recorded.</div>
            )}
          </div>
        </div>

        {/* Portfolio exposure */}
        <div className="bg-white rounded-xl border border-slate-200 shadow-sm p-5">
          <h2 className="font-bold text-slate-800 mb-4 flex items-center gap-2">
            <Brain className="w-4 h-4 text-purple-500" />
            Portfolio Exposure
          </h2>
          {exposureData.length > 0 ? (
            <>
              <ResponsiveContainer width="100%" height={220}>
                <PieChart>
                  <Pie
                    data={exposureData}
                    dataKey="value"
                    nameKey="name"
                    cx="50%"
                    cy="50%"
                    outerRadius={85}
                    innerRadius={35}
                  >
                    {exposureData.map((entry) => (
                      <Cell key={entry.name} fill={SECTOR_COLORS[entry.name] || '#9ca3af'} />
                    ))}
                  </Pie>
                  <Tooltip formatter={(v) => `${v}%`} />
                  <Legend />
                </PieChart>
              </ResponsiveContainer>

              {exposure?.committee_overlap && (
                <div className="mt-4 pt-4 border-t border-slate-100">
                  <div className="text-xs font-medium text-slate-400 mb-2">
                    COMMITTEE OVERLAP
                  </div>
                  <div className="space-y-1">
                    {exposure.committee_overlap.map((co, i) => (
                      <div key={i} className="flex items-center justify-between text-sm">
                        <span className="text-slate-600">{co.committee} ↔ {co.sector}</span>
                        <span className="font-medium text-amber-600">{co.overlap_score}%</span>
                      </div>
                    ))}
                  </div>
                </div>
              )}
            </>
          ) : (
            <div className="py-8 text-center text-sm text-slate-400">
              No exposure data available.
            </div>
          )}
        </div>
      </div>

      {/* AI analysis */}
      {exposure?.ai_analysis && (
        <div className="bg-gradient-to-br from-purple-50 to-blue-50 rounded-xl border border-purple-200 p-5">
          <h2 className="font-bold text-slate-800 mb-2 flex items-center gap-2">
            <Brain className="w-4 h-4 text-purple-600" />
            AI Analysis
          </h2>
          <p className="text-sm text-slate-700 leading-relaxed">{exposure.ai_analysis}</p>
        </div>
      )}
    </div>
  )
}
