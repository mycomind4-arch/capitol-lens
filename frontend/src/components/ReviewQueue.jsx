import { useEffect, useState } from 'react'
import { ExternalLink, LockKeyhole, RefreshCw, FileText } from 'lucide-react'
import { api } from '../api/client'

function Field({ label, value }) {
  if (value === null || value === undefined || value === '') return null
  return <div><div className="text-xs uppercase tracking-wide text-slate-400">{label}</div><div className="text-sm text-slate-800 break-words">{String(value)}</div></div>
}

export default function ReviewQueue() {
  const [token, setToken] = useState(() => sessionStorage.getItem('capitolLensReviewToken') || '')
  const [input, setInput] = useState('')
  const [data, setData] = useState(null)
  const [loading, setLoading] = useState(false)
  const [error, setError] = useState('')

  async function loadCandidates(accessToken = token) {
    setLoading(true); setError('')
    try {
      const result = await api.getReviewCandidates(accessToken)
      sessionStorage.setItem('capitolLensReviewToken', accessToken)
      setToken(accessToken); setData(result)
    } catch (err) {
      setData(null)
      setError(err.message.includes('401') ? 'That access code was not accepted.' : err.message)
    } finally { setLoading(false) }
  }

  useEffect(() => { if (token) loadCandidates(token) }, [])

  function signOut() {
    sessionStorage.removeItem('capitolLensReviewToken')
    setToken(''); setInput(''); setData(null); setError('')
  }

  if (!data) return (
    <div className="max-w-lg mx-auto mt-10 bg-white border border-slate-200 rounded-2xl shadow-sm p-7">
      <div className="w-12 h-12 rounded-xl bg-slate-100 flex items-center justify-center mb-4"><LockKeyhole className="w-6 h-6 text-slate-600" /></div>
      <h1 className="text-xl font-bold text-slate-900">Private filing review</h1>
      <p className="text-sm text-slate-500 mt-2">Enter your private review access code to load the House filing candidates. The code is kept only for this browser-tab session.</p>
      <form className="mt-5 space-y-3" onSubmit={(e) => { e.preventDefault(); loadCandidates(input.trim()) }}>
        <input type="password" autoComplete="current-password" value={input} onChange={(e) => setInput(e.target.value)} placeholder="Review access code" className="w-full rounded-lg border border-slate-300 px-3 py-2.5 text-sm" />
        <button disabled={!input.trim() || loading} className="w-full rounded-lg bg-slate-900 text-white py-2.5 text-sm font-semibold disabled:opacity-50">{loading ? 'Checking access…' : 'Unlock review queue'}</button>
      </form>
      {error && <p className="text-sm text-rose-600 mt-3">{error}</p>}
    </div>
  )

  return (
    <div className="space-y-5 animate-fade-in">
      <div className="flex flex-wrap items-end justify-between gap-3">
        <div><div className="text-xs font-semibold uppercase tracking-wider text-amber-700">Private workspace · House PTRs</div><h1 className="text-2xl font-bold text-slate-900 mt-1">Disclosure review queue</h1><p className="text-sm text-slate-500 mt-1">{data.total} parsed candidates awaiting manual review. None are counted as confirmed trades.</p></div>
        <div className="flex gap-2">
          <button onClick={() => loadCandidates()} disabled={loading} className="inline-flex items-center gap-2 px-3 py-2 rounded-lg border border-slate-300 text-sm"><RefreshCw className="w-4 h-4" /> Refresh</button>
          <button onClick={signOut} className="px-3 py-2 rounded-lg border border-slate-300 text-sm">Lock</button>
        </div>
      </div>
      {error && <div className="rounded-lg bg-rose-50 border border-rose-200 p-3 text-sm text-rose-700">{error}</div>}
      <div className="grid sm:grid-cols-3 gap-3">
        <div className="bg-white rounded-xl border border-slate-200 p-4"><div className="text-xs text-slate-500">Pending candidates</div><div className="text-2xl font-bold text-slate-900">{data.total}</div></div>
        <div className="bg-white rounded-xl border border-slate-200 p-4"><div className="text-xs text-slate-500">Source</div><div className="text-lg font-semibold text-slate-900">U.S. House</div></div>
        <div className="bg-white rounded-xl border border-slate-200 p-4"><div className="text-xs text-slate-500">Review status</div><div className="text-lg font-semibold text-amber-700">Pending</div></div>
      </div>
      <div className="space-y-3">
        {data.items.map((item) => {
          const p = item.payload || {}
          return (
            <article key={item.id} className="bg-white rounded-xl border border-slate-200 shadow-sm p-4 sm:p-5">
              <div className="flex flex-wrap items-start justify-between gap-3">
                <div><div className="font-semibold text-slate-900">{p.asset || 'Asset not parsed'}</div><div className="text-sm text-slate-600 mt-1">{item.member_name || p.member_name || 'Member not identified'}{p.ticker ? ' · ' + p.ticker : ''}</div></div>
                <span className="px-2.5 py-1 rounded-full bg-amber-100 text-amber-800 text-xs font-semibold">Needs verification</span>
              </div>
              <div className="grid grid-cols-2 md:grid-cols-4 gap-4 mt-4">
                <Field label="Transaction" value={p.transaction_type} /><Field label="Transaction date" value={p.transaction_date} /><Field label="Notification date" value={p.notification_date} /><Field label="Disclosed range" value={p.amount_range} />
              </div>
              <div className="flex flex-wrap items-center justify-between gap-2 mt-4 pt-3 border-t border-slate-100">
                <div className="text-xs text-slate-500 flex items-center gap-1"><FileText className="w-3.5 h-3.5" /> Filing {item.filing_id} · filed {item.filing_date || 'date unavailable'}</div>
                <a href={item.source_url} target="_blank" rel="noreferrer" className="inline-flex items-center gap-1 text-sm font-medium text-blue-700 hover:underline">Open official filing <ExternalLink className="w-3.5 h-3.5" /></a>
              </div>
            </article>
          )
        })}
      </div>
      <p className="text-xs text-slate-500">Parser output is experimental. Confirm each row against the linked official PDF. Disclosed dollar values are ranges, not exact transaction prices. This screen is read-only; candidates are not promoted to the trade feed.</p>
    </div>
  )
}
