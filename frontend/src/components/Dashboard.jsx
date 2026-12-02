import { useState, useEffect } from 'react'
import { Link } from 'react-router-dom'
import {
  TrendingUp,
  AlertTriangle,
  Users,
  Activity,
  ArrowUpRight,
  ArrowDownRight,
  Flame,
} from 'lucide-react'
import {
  BarChart,
  Bar,
  XAxis,
  YAxis,
  Tooltip,
  ResponsiveContainer,
  PieChart,
  Pie,
  Cell,
  Legend,
} from 'recharts'
import { api } from '../api/client'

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

function StatCard({ icon: Icon, label, value, sublabel, color = 'text-slate-900' }) {
  return (
    <div className="bg-white rounded-xl border border-slate-200 p-5 shadow-sm">
      <div className="flex items-center justify-between mb-2">
        <span className="text-sm font-medium text-slate-500">{label}</span>
        <Icon className="w-5 h-5 text-slate-400" />
      </div>
      <div className={`text-3xl font-bold ${color}`}>{value}</div>
      {sublabel && <div className="text-xs text-slate-400 mt-1">{sublabel}</div>}
    </div>
  )
}

function TradeRow({ trade }) {
  const isBuy = trade.transaction_type?.toLowerCase().includes('buy') ||
               trade.transaction_type?.toLowerCase().includes('purchase')
  return (
    <Link
      to={`/app/member/${trade.member_id}`}
      className="flex items-center gap-3 py-2.5 px-3 rounded-lg hover:bg-slate-50 transition-colors"
    >
      <div className={`px-2 py-0.5 rounded text-xs font-bold border ${
        isBuy ? 'trade-buy' : 'trade-sale'
      }`}>
        {isBuy ? 'BUY' : 'SELL'}
      </div>
      <div className="flex-1 min-w-0">
        <div className="flex items-center gap-2">
          <span className="font-semibold text-sm">{trade.ticker}</span>
          <span className="text-xs text-slate-400 truncate">{trade.company_name}</span>
        </div>
        <div className="text-xs text-slate-500">
          {trade.member_name || 'Unknown'} · {trade.transaction_date}
        </div>
      </div>
      <div className="text-sm font-medium text-slate-600">
        {trade.amount_low ? `$${(trade.amount_low / 1000).toFixed(0)}k` : '—'}
        {trade.amount_high ? `–$${(trade.amount_high / 1000).toFixed(0)}k` : ''}
      </div>
    </Link>
  )
}

function AlertCard({ alert }) {
  const scoreClass = alert.pattern_score >= 75 ? 'score-high' :
                     alert.pattern_score >= 50 ? 'score-medium' : 'score-low'
  return (
    <div className="flex items-start gap-3 py-2.5 px-3 rounded-lg border border-slate-100">
      <div className={`px-2 py-1 rounded text-sm font-bold ${scoreClass} flex-shrink-0`}>
        {alert.pattern_score}
      </div>
      <div className="min-w-0">
        <div className="text-sm font-medium text-slate-800">{alert.alert_type}</div>
        <div className="text-xs text-slate-500 mt-0.5">{alert.description}</div>
      </div>
    </div>
  )
}

export default function Dashboard() {
  const [data, setData] = useState(null)
  const [loading, setLoading] = useState(true)
  const [error, setError] = useState(null)

  useEffect(() => {
    api.getDashboard()
      .then(setData)
      .catch((e) => setError(e.message))
      .finally(() => setLoading(false))
  }, [])

  if (loading) {
    return (
      <div className="flex items-center justify-center h-64">
        <div className="text-slate-400 animate-pulse">Loading intelligence data...</div>
      </div>
    )
  }

  if (error) {
    return (
      <div className="bg-amber-50 border border-amber-200 rounded-xl p-6 text-center">
        <p className="text-amber-700 font-medium mb-2">Couldn't load live data</p>
        <p className="text-sm text-amber-600">
          The backend may not be running. Start it with <code>uvicorn app.main:app --reload</code>
        </p>
      </div>
    )
  }

  const recentTrades = data?.recent_trades || []
  const topAlerts = data?.top_alerts || []
  const sectorBreakdown = data?.sector_breakdown || []
  const stats = data?.stats || {}

  return (
    <div className="space-y-6 animate-fade-in">
      {/* Stat cards */}
      <div className="grid grid-cols-2 lg:grid-cols-4 gap-4">
        <StatCard
          icon={Flame}
          label="Trades Today"
          value={stats.trades_today || 0}
          sublabel={`${stats.active_members || 0} active members`}
          color="text-rose-600"
        />
        <StatCard
          icon={Activity}
          label="Total Trades"
          value={stats.total_trades || 0}
          sublabel="All time tracked"
        />
        <StatCard
          icon={AlertTriangle}
          label="Active Alerts"
          value={stats.active_alerts || 0}
          sublabel="Flagged patterns"
          color="text-amber-600"
        />
        <StatCard
          icon={Users}
          label="Tracked Members"
          value={stats.total_members || 0}
          sublabel="House + Senate"
        />
      </div>

      <Link to="/app/review" className="block bg-amber-50 border border-amber-200 rounded-xl p-5 hover:bg-amber-100 transition-colors">
        <div className="flex items-center justify-between gap-4">
          <div>
            <div className="text-sm font-semibold text-amber-900">House disclosure review queue</div>
            <div className="text-sm text-amber-800 mt-1">Parsed filing candidates awaiting manual verification. These are not confirmed trades.</div>
          </div>
          <div className="text-right shrink-0">
            <div className="text-3xl font-bold text-amber-900 tabular-nums">{stats.pending_review_candidates ?? 0}</div>
            <div className="text-xs text-amber-700">pending review →</div>
          </div>
        </div>
      </Link>

      <div className="grid lg:grid-cols-3 gap-6">
        {/* Recent trades feed */}
        <div className="lg:col-span-2 bg-white rounded-xl border border-slate-200 shadow-sm">
          <div className="flex items-center justify-between px-5 py-4 border-b border-slate-100">
            <h2 className="font-bold text-slate-800 flex items-center gap-2">
              <TrendingUp className="w-4 h-4 text-emerald-500" />
              Recent Trades
            </h2>
            <Link to="/app/trades" className="text-xs text-blue-600 hover:underline">
              View all →
            </Link>
          </div>
          <div className="px-3 py-2">
            {recentTrades.length > 0 ? (
              recentTrades.slice(0, 10).map((t) => <TradeRow key={t.id} trade={t} />)
            ) : (
              <div className="py-8 text-center text-sm text-slate-400">
                No confirmed trades yet. Review the imported filing candidates above before adding any here.
              </div>
            )}
          </div>
        </div>

        {/* Alerts */}
        <div className="bg-white rounded-xl border border-slate-200 shadow-sm">
          <div className="flex items-center justify-between px-5 py-4 border-b border-slate-100">
            <h2 className="font-bold text-slate-800 flex items-center gap-2">
              <AlertTriangle className="w-4 h-4 text-amber-500" />
              Alerts
            </h2>
            <Link to="/app/intelligence" className="text-xs text-blue-600 hover:underline">
              Details →
            </Link>
          </div>
          <div className="px-3 py-2">
            {topAlerts.length > 0 ? (
              topAlerts.map((a) => <AlertCard key={a.id} alert={a} />)
            ) : (
              <div className="py-8 text-center text-sm text-slate-400">
                No alerts triggered.
              </div>
            )}
          </div>
        </div>
      </div>

      {/* Sector breakdown chart */}
      {sectorBreakdown.length > 0 && (
        <div className="grid lg:grid-cols-2 gap-6">
          <div className="bg-white rounded-xl border border-slate-200 shadow-sm p-5">
            <h2 className="font-bold text-slate-800 mb-4">Sector Exposure</h2>
            <ResponsiveContainer width="100%" height={250}>
              <PieChart>
                <Pie
                  data={sectorBreakdown}
                  dataKey="value"
                  nameKey="name"
                  cx="50%"
                  cy="50%"
                  outerRadius={90}
                  innerRadius={40}
                >
                  {sectorBreakdown.map((entry) => (
                    <Cell key={entry.name} fill={SECTOR_COLORS[entry.name] || '#9ca3af'} />
                  ))}
                </Pie>
                <Tooltip />
                <Legend />
              </PieChart>
            </ResponsiveContainer>
          </div>

          <div className="bg-white rounded-xl border border-slate-200 shadow-sm p-5">
            <h2 className="font-bold text-slate-800 mb-4">Trades by Sector</h2>
            <ResponsiveContainer width="100%" height={250}>
              <BarChart data={sectorBreakdown}>
                <XAxis dataKey="name" tick={{ fontSize: 11 }} axisLine={{ stroke: '#e2e8f0' }} />
                <YAxis tick={{ fontSize: 11 }} axisLine={{ stroke: '#e2e8f0' }} />
                <Tooltip />
                <Bar dataKey="value" fill="#1e40af" radius={[4, 4, 0, 0]} />
              </BarChart>
            </ResponsiveContainer>
          </div>
        </div>
      )}
    </div>
  )
}
