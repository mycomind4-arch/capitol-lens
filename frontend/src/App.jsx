import { Outlet, NavLink, Link } from 'react-router-dom'
import { Landmark, TrendingUp, Brain, ArrowLeft, Menu, ClipboardCheck } from 'lucide-react'

export default function App() {
  return (
    <div className="min-h-screen flex flex-col bg-slate-50">
      <header className="bg-slate-900 text-white sticky top-0 z-50 shadow-lg">
        <div className="max-w-7xl mx-auto px-4 sm:px-6">
          <div className="flex items-center justify-between h-16">
            <Link to="/" className="flex items-center gap-2">
              <Landmark className="w-7 h-7 text-amber-400" />
              <div>
                <span className="text-xl font-bold tracking-tight">CapitolLens</span>
                <span className="hidden sm:inline ml-2 text-sm text-slate-400">Research workspace</span>
              </div>
            </Link>
            <nav className="flex items-center gap-1">
              <NavLink to="/app" end className={({ isActive }) => `flex items-center gap-1.5 px-3 py-2 rounded-lg text-sm font-medium transition-colors ${isActive ? 'bg-slate-700 text-white' : 'text-slate-300 hover:bg-slate-800'}`}>
                <TrendingUp className="w-4 h-4" /><span className="hidden sm:inline">Dashboard</span>
              </NavLink>
              <NavLink to="/app/trades" className={({ isActive }) => `flex items-center gap-1.5 px-3 py-2 rounded-lg text-sm font-medium transition-colors ${isActive ? 'bg-slate-700 text-white' : 'text-slate-300 hover:bg-slate-800'}`}>
                <Menu className="w-4 h-4" /><span className="hidden sm:inline">Trades</span>
              </NavLink>
              <NavLink to="/app/intelligence" className={({ isActive }) => `flex items-center gap-1.5 px-3 py-2 rounded-lg text-sm font-medium transition-colors ${isActive ? 'bg-slate-700 text-white' : 'text-slate-300 hover:bg-slate-800'}`}>
                <Brain className="w-4 h-4" /><span className="hidden sm:inline">Intelligence</span>
              </NavLink>
              <NavLink to="/app/review" className={({ isActive }) => isActive ? 'flex items-center gap-1.5 px-3 py-2 rounded-lg text-sm font-medium bg-slate-700 text-white' : 'flex items-center gap-1.5 px-3 py-2 rounded-lg text-sm font-medium text-slate-300 hover:bg-slate-800'}>
                <ClipboardCheck className="w-4 h-4" /><span className="hidden sm:inline">Review Queue</span>
              </NavLink>
              <Link to="/" className="ml-2 hidden items-center gap-1 rounded-lg px-3 py-2 text-xs font-medium text-slate-400 hover:bg-slate-800 hover:text-white sm:flex"><ArrowLeft className="h-3.5 w-3.5" /> Public site</Link>
            </nav>
          </div>
        </div>
      </header>
      <main className="flex-1 max-w-7xl w-full mx-auto px-4 sm:px-6 py-6">
        <Outlet />
      </main>
      <footer className="bg-slate-900 text-slate-400 py-4 px-4 text-center text-xs">
        <p>CapitolLens aggregates publicly available financial disclosure data. It flags patterns for further research; it does not accuse individuals or provide investment advice.</p>
      </footer>
    </div>
  )
}
