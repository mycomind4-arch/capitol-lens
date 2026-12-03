import { useState, useEffect } from 'react'
import { Search, Filter, TrendingUp, TrendingDown } from 'lucide-react'
import { Link } from 'react-router-dom'
import { api } from '../api/client'
import { getTransactionDisplay } from '../utils/transactions'

export default function TradeFeed() {
  const [trades, setTrades] = useState([])
  const [loading, setLoading] = useState(true)
  const [filters, setFilters] = useState({
    ticker: new URLSearchParams(window.location.search).get('ticker') || '',
    transaction_type: '',
    member_id: '',
  })

  useEffect(() => {
    setLoading(true)
    const params = {}
    if (filters.ticker) params.ticker = filters.ticker
    if (filters.transaction_type) params.transaction_type = filters.transaction_type

    api.getTrades(params)
      .then((data) => setTrades(Array.isArray(data) ? data : []))
      .catch(() => setTrades([]))
      .finally(() => setLoading(false))
  }, [filters])

  return (
    <div className="space-y-4 animate-fade-in">
      <h1 className="text-2xl font-bold text-slate-900">Trade Feed</h1>

      {/* Filters */}
      <div className="bg-white rounded-xl border border-slate-200 shadow-sm p-4">
        <div className="flex flex-wrap gap-3">
          <div className="flex-1 min-w-[180px]">
            <div className="relative">
              <Search className="absolute left-3 top-1/2 -translate-y-1/2 w-4 h-4 text-slate-400" />
              <input
                type="text"
                placeholder="Filter by ticker..."
                value={filters.ticker}
                onChange={(e) => setFilters({ ...filters, ticker: e.target.value })}
                className="w-full pl-9 pr-3 py-2 rounded-lg border border-slate-200 text-sm focus:ring-2 focus:ring-blue-500 focus:border-transparent"
              />
            </div>
          </div>
          <select
            value={filters.transaction_type}
            onChange={(e) => setFilters({ ...filters, transaction_type: e.target.value })}
            className="px-3 py-2 rounded-lg border border-slate-200 text-sm bg-white"
          >
            <option value="">All types</option>
            <option value="purchase">Purchase</option>
            <option value="sale">Sale</option>
          </select>
        </div>
      </div>

      {/* Trade table */}
      <div className="bg-white rounded-xl border border-slate-200 shadow-sm overflow-hidden">
        {loading ? (
          <div className="py-12 text-center text-slate-400 animate-pulse">Loading trades...</div>
        ) : trades.length === 0 ? (
          <div className="py-12 text-center text-slate-400">
            No trades found. Try adjusting filters or run the seed script.
          </div>
        ) : (
          <div className="overflow-x-auto">
            <table className="w-full text-sm">
              <thead className="bg-slate-50 text-slate-500 text-xs uppercase tracking-wider">
                <tr>
                  <th className="text-left px-4 py-3 font-medium">Type</th>
                  <th className="text-left px-4 py-3 font-medium">Ticker</th>
                  <th className="text-left px-4 py-3 font-medium">Member</th>
                  <th className="text-left px-4 py-3 font-medium">Date</th>
                  <th className="text-right px-4 py-3 font-medium">Amount</th>
                  <th className="text-left px-4 py-3 font-medium">Disclosed</th>
                </tr>
              </thead>
              <tbody className="divide-y divide-slate-100">
                {trades.map((t) => {
                  const transaction = getTransactionDisplay(t.transaction_type)
                  return (
                    <tr key={t.id} className="hover:bg-slate-50 transition-colors">
                      <td className="px-4 py-3">
                        <span className={`inline-flex items-center gap-1 px-2 py-0.5 rounded text-xs font-bold border ${
                          transaction.className
                        }`}>
                          {transaction.side === 'buy' ? <TrendingUp className="w-3 h-3" /> : transaction.side === 'sell' ? <TrendingDown className="w-3 h-3" /> : null}
                          {transaction.label}
                        </span>
                      </td>
                      <td className="px-4 py-3 font-semibold">{t.ticker}</td>
                      <td className="px-4 py-3">
                        <Link
                          to={`/app/member/${t.member_id}`}
                          className="text-blue-600 hover:underline"
                        >
                          {t.member_name || '—'}
                        </Link>
                      </td>
                      <td className="px-4 py-3 text-slate-600">{t.transaction_date}</td>
                      <td className="px-4 py-3 text-right text-slate-600">
                        {t.amount_low ? `$${(t.amount_low / 1000).toFixed(0)}k` : '—'}
                        {t.amount_high ? `–$${(t.amount_high / 1000).toFixed(0)}k` : ''}
                      </td>
                      <td className="px-4 py-3 text-slate-400 text-xs">{t.disclosure_date}</td>
                    </tr>
                  )
                })}
              </tbody>
            </table>
          </div>
        )}
      </div>
    </div>
  )
}
