import { useState } from 'react'
import { Link } from 'react-router-dom'
import {
  ArrowDownRight, ArrowRight, ArrowUpRight, BarChart3, BookOpen,
  Building2, CheckCircle2, ChevronRight, CircleDot, FileSearch,
  Landmark, Layers3, LineChart, Menu, Network, Search, ShieldCheck,
  Sparkles, Users, X
} from 'lucide-react'

const examples = [
  'Show congressional trades in defense companies',
  'Explore financial disclosures by committee',
  'Compare reported trades with public policy activity',
]

const pillars = [
  {
    icon: FileSearch,
    number: '01',
    title: 'Follow the filings',
    copy: 'Search public financial disclosures and see what was reported, when it was filed, and where the original record lives.',
  },
  {
    icon: Network,
    number: '02',
    title: 'Connect the context',
    copy: 'Explore possible intersections between reported holdings, committee assignments, legislation, and public decisions.',
  },
  {
    icon: ShieldCheck,
    number: '03',
    title: 'Inspect the evidence',
    copy: 'Every finding should lead back to its source. Clear methodology, visible caveats, and a distinction between fact and inference.',
  },
]

const previewRows = [
  { initials: 'JD', name: 'Example disclosure', role: 'House · Illustrative record', ticker: 'NVDA', action: 'PURCHASE', tone: 'buy', amount: '$1k–$15k', date: 'Filed example' },
  { initials: 'AS', name: 'Example disclosure', role: 'Senate · Illustrative record', ticker: 'XOM', action: 'SALE', tone: 'sell', amount: '$15k–$50k', date: 'Filed example' },
  { initials: 'MR', name: 'Example disclosure', role: 'House · Illustrative record', ticker: 'RTX', action: 'PURCHASE', tone: 'buy', amount: '$1k–$15k', date: 'Filed example' },
]

function Brand({ light = false }) {
  return (
    <Link to="/" className="inline-flex items-center gap-3">
      <span className={`grid h-10 w-10 place-items-center rounded-xl ${light ? 'bg-white/10 text-lime-300 ring-1 ring-white/15' : 'bg-[#142b3b] text-lime-300'}`}>
        <Landmark size={21} strokeWidth={1.8} />
      </span>
      <span className="text-[19px] font-semibold tracking-[-0.04em]">Capitol<span className={light ? 'text-lime-300' : 'text-[#668d60]'}>Lens</span></span>
    </Link>
  )
}

function MiniChart() {
  return (
    <svg viewBox="0 0 520 150" className="h-full w-full" role="img" aria-label="Illustrative market context line chart">
      <defs>
        <linearGradient id="chartFill" x1="0" x2="0" y1="0" y2="1">
          <stop offset="0%" stopColor="#b5d99b" stopOpacity=".25" />
          <stop offset="100%" stopColor="#b5d99b" stopOpacity="0" />
        </linearGradient>
      </defs>
      {[25, 65, 105].map(y => <line key={y} x1="0" x2="520" y1={y} y2={y} stroke="#ffffff" strokeOpacity=".09" strokeDasharray="4 6" />)}
      <path d="M0 116 C35 112 44 88 78 95 S125 119 157 84 S207 90 237 67 S285 78 318 55 S361 69 395 42 S451 56 480 25 S505 33 520 16 L520 150 L0 150 Z" fill="url(#chartFill)" />
      <path d="M0 116 C35 112 44 88 78 95 S125 119 157 84 S207 90 237 67 S285 78 318 55 S361 69 395 42 S451 56 480 25 S505 33 520 16" fill="none" stroke="#b5d99b" strokeWidth="2.5" strokeLinecap="round" />
      <circle cx="480" cy="25" r="4" fill="#b5d99b" />
      <circle cx="480" cy="25" r="9" fill="#b5d99b" fillOpacity=".14" />
    </svg>
  )
}

export default function LandingPage() {
  const [query, setQuery] = useState('')
  const [menuOpen, setMenuOpen] = useState(false)
  const submitSearch = (event) => {
    event.preventDefault()
    window.location.href = query.trim() ? '/app/trades?ticker=' + encodeURIComponent(query.trim().toUpperCase()) : '/app/trades'
  }

  return (
    <div className="min-h-screen overflow-hidden bg-[#f5f4ef] text-[#172a35]">
      <header className="relative z-20 border-b border-[#172a35]/10 bg-[#f5f4ef]/90 backdrop-blur-xl">
        <div className="mx-auto flex max-w-7xl items-center justify-between px-5 py-4 sm:px-8">
          <Brand />
          <nav className="hidden items-center gap-8 text-[13px] font-medium text-[#52616a] md:flex">
            <a href="#how-it-works" className="transition hover:text-[#172a35]">How it works</a>
            <a href="#principles" className="transition hover:text-[#172a35]">Our principles</a>
            <a href="#about" className="transition hover:text-[#172a35]">About</a>
          </nav>
          <div className="hidden items-center gap-5 md:flex">
            <Link to="/app" className="text-[13px] font-semibold text-[#334b55] hover:text-[#668d60]">Explore the data</Link>
            <Link to="/app" className="inline-flex items-center gap-2 rounded-full bg-[#172f3d] px-5 py-3 text-[13px] font-semibold text-white shadow-lg shadow-[#172f3d]/10 transition hover:-translate-y-0.5 hover:bg-[#254657]">
              Open CapitolLens <ArrowUpRight size={15} />
            </Link>
          </div>
          <button onClick={() => setMenuOpen(!menuOpen)} className="rounded-lg p-2 text-[#172a35] md:hidden" aria-label="Toggle navigation">
            {menuOpen ? <X size={22} /> : <Menu size={22} />}
          </button>
        </div>
        {menuOpen && <div className="grid gap-3 border-t border-[#172a35]/10 px-5 py-5 text-sm md:hidden"><a href="#how-it-works" onClick={() => setMenuOpen(false)}>How it works</a><a href="#principles" onClick={() => setMenuOpen(false)}>Our principles</a><Link to="/app">Explore the data <ArrowRight className="inline" size={14} /></Link></div>}
      </header>

      <main>
        <section className="relative isolate bg-[#122b3a] text-white">
          <div className="pointer-events-none absolute inset-0 opacity-[.13]" style={{ backgroundImage: 'linear-gradient(rgba(255,255,255,.12) 1px, transparent 1px), linear-gradient(90deg, rgba(255,255,255,.12) 1px, transparent 1px)', backgroundSize: '56px 56px' }} />
          <div className="pointer-events-none absolute -right-40 -top-48 h-[620px] w-[620px] rounded-full border border-white/10" />
          <div className="pointer-events-none absolute -right-16 -top-24 h-[420px] w-[420px] rounded-full border border-white/10" />
          <div className="relative mx-auto grid max-w-7xl items-center gap-14 px-5 pb-20 pt-20 sm:px-8 sm:pb-28 sm:pt-28 lg:grid-cols-[1.02fr_.98fr] lg:gap-10">
            <div className="max-w-2xl">
              <div className="mb-7 inline-flex items-center gap-2 rounded-full border border-lime-200/20 bg-lime-200/[.07] px-3.5 py-2 text-[11px] font-semibold uppercase tracking-[.17em] text-lime-200">
                <span className="h-1.5 w-1.5 rounded-full bg-lime-300" /> Public-record financial intelligence
              </div>
              <h1 className="text-[clamp(3.3rem,7vw,6.4rem)] font-semibold leading-[.98] tracking-[-.075em]">
                Follow the money.<br /><span className="font-serif font-normal italic tracking-[-.065em] text-lime-200">Find the context.</span>
              </h1>
              <p className="mt-8 max-w-xl text-base leading-8 text-[#c2cdd0] sm:text-lg">
                A clearer view of congressional financial disclosures—and the public decisions, industries, and institutions around them.
              </p>
              <form onSubmit={submitSearch} className="mt-9 flex max-w-xl items-center rounded-2xl border border-white/15 bg-white/[.08] p-2 shadow-2xl shadow-black/10 backdrop-blur">
                <Search className="ml-3 shrink-0 text-lime-200" size={19} />
                <input value={query} onChange={e => setQuery(e.target.value)} placeholder="Search a company, ticker, or lawmaker…" className="min-w-0 flex-1 bg-transparent px-3 py-3 text-sm text-white outline-none placeholder:text-[#a9b8bc]" aria-label="Search company, ticker, or lawmaker" />
                <button className="inline-flex shrink-0 items-center gap-2 rounded-xl bg-lime-200 px-4 py-3 text-sm font-bold text-[#1b3440] transition hover:bg-lime-100">Explore <ArrowRight size={15} /></button>
              </form>
              <div className="mt-5 flex flex-wrap gap-x-5 gap-y-2 text-[11px] text-[#9fb0b5]">
                <span className="inline-flex items-center gap-1.5"><CheckCircle2 size={13} className="text-lime-300" /> Public-source research</span>
                <span className="inline-flex items-center gap-1.5"><CheckCircle2 size={13} className="text-lime-300" /> Evidence-first analysis</span>
                <span className="inline-flex items-center gap-1.5"><CheckCircle2 size={13} className="text-lime-300" /> Free to explore</span>
              </div>
            </div>

            <div className="relative mx-auto w-full max-w-[590px] lg:ml-auto">
              <div className="absolute -inset-5 rounded-[2rem] bg-lime-200/5 blur-2xl" />
              <div className="relative overflow-hidden rounded-[1.7rem] border border-white/15 bg-[#0c202c] shadow-2xl shadow-black/30">
                <div className="flex items-center justify-between border-b border-white/10 px-5 py-4">
                  <div className="flex items-center gap-2 text-xs font-semibold tracking-wide text-white/80"><span className="h-2 w-2 rounded-full bg-lime-300" /> CAPITOLLENS / RESEARCH VIEW</div>
                  <span className="rounded-full border border-amber-200/20 bg-amber-200/10 px-2.5 py-1 text-[9px] font-semibold uppercase tracking-wider text-amber-100">Illustrative preview</span>
                </div>
                <div className="grid grid-cols-3 divide-x divide-white/10 border-b border-white/10">
                  {[['01','Disclosures'],['02','Committees'],['03','Connections']].map(([n,label]) => <div key={label} className="px-4 py-4"><div className="text-[10px] text-white/35">{n}</div><div className="mt-1 text-xs font-medium text-white/80">{label}</div></div>)}
                </div>
                <div className="p-5 sm:p-6">
                  <div className="flex items-end justify-between">
                    <div><div className="text-[10px] uppercase tracking-[.16em] text-white/40">Market context</div><div className="mt-1 text-xl font-semibold tracking-tight">Research the signal</div></div>
                    <div className="flex items-center gap-1 text-[10px] text-lime-200"><CircleDot size={11} /> Preview only</div>
                  </div>
                  <div className="mt-5 h-32"><MiniChart /></div>
                  <div className="mt-1 flex justify-between text-[9px] text-white/30"><span>DISCLOSURE FILED</span><span>PUBLIC CONTEXT</span><span>RESEARCH</span></div>
                  <div className="mt-6 overflow-hidden rounded-xl border border-white/10">
                    <div className="grid grid-cols-[1fr_auto_auto] gap-3 bg-white/[.04] px-4 py-3 text-[9px] font-semibold uppercase tracking-[.13em] text-white/35"><span>Illustrative records</span><span>Action</span><span>Range</span></div>
                    {previewRows.map(row => <div key={row.ticker} className="grid grid-cols-[1fr_auto_auto] items-center gap-3 border-t border-white/[.07] px-4 py-3">
                      <div className="flex min-w-0 items-center gap-3"><span className="grid h-8 w-8 shrink-0 place-items-center rounded-lg bg-white/10 text-[10px] font-bold text-white/70">{row.initials}</span><div className="min-w-0"><div className="text-xs font-semibold text-white">{row.ticker} <span className="ml-1 font-normal text-white/45">{row.name}</span></div><div className="mt-0.5 truncate text-[9px] text-white/35">{row.role}</div></div></div>
                      <span className={`rounded-md px-2 py-1 text-[8px] font-bold tracking-wide ${row.tone === 'buy' ? 'bg-lime-200/10 text-lime-200' : 'bg-rose-300/10 text-rose-200'}`}>{row.action}</span>
                      <span className="text-[10px] text-white/65">{row.amount}</span>
                    </div>)}
                  </div>
                  <p className="mt-4 text-[9px] leading-4 text-white/35">Concept illustration only. These rows and chart are not real disclosures, current trades, or investment signals.</p>
                </div>
              </div>
              <div className="absolute -bottom-6 -left-5 hidden items-center gap-3 rounded-2xl border border-white/10 bg-[#1c3947] px-4 py-3 shadow-xl sm:flex">
                <span className="grid h-9 w-9 place-items-center rounded-xl bg-lime-200/10 text-lime-200"><ShieldCheck size={18} /></span>
                <div><div className="text-[11px] font-semibold text-white">Evidence over speculation</div><div className="mt-0.5 text-[9px] text-white/45">Sources attached to every finding</div></div>
              </div>
            </div>
          </div>
          <div className="relative border-t border-white/10">
            <div className="mx-auto flex max-w-7xl flex-wrap items-center justify-between gap-4 px-5 py-5 text-[10px] uppercase tracking-[.17em] text-white/40 sm:px-8">
              <span>Built for citizens, journalists & researchers</span><span className="flex items-center gap-2"><span className="h-px w-8 bg-lime-200/50" /> Transparency is the starting point</span>
            </div>
          </div>
        </section>

        <section id="how-it-works" className="mx-auto max-w-7xl px-5 py-24 sm:px-8 sm:py-32">
          <div className="grid gap-10 lg:grid-cols-[.8fr_1.2fr] lg:gap-20">
            <div>
              <div className="text-[11px] font-bold uppercase tracking-[.2em] text-[#668d60]">A wider lens</div>
              <h2 className="mt-5 max-w-md text-4xl font-semibold leading-[1.08] tracking-[-.06em] sm:text-5xl">A disclosure is a starting point. <span className="font-serif font-normal italic text-[#668d60]">Context is the story.</span></h2>
              <p className="mt-6 max-w-sm text-sm leading-7 text-[#64727a]">Public filings can be hard to navigate and easy to misread. CapitolLens is being built to make the records easier to search, understand, and verify.</p>
              <Link to="/app" className="mt-8 inline-flex items-center gap-2 text-sm font-bold text-[#193443] hover:text-[#668d60]">Explore the research workspace <ArrowUpRight size={16} /></Link>
            </div>
            <div className="grid gap-4 sm:grid-cols-3">
              {pillars.map(item => <article key={item.number} className="group rounded-2xl border border-[#172a35]/10 bg-white/70 p-6 transition hover:-translate-y-1 hover:border-[#668d60]/40 hover:shadow-xl hover:shadow-[#172a35]/5">
                <div className="flex items-center justify-between"><span className="text-[10px] font-bold tracking-[.18em] text-[#9aa5a4]">{item.number}</span><item.icon size={20} className="text-[#668d60]" strokeWidth={1.7} /></div>
                <h3 className="mt-12 text-lg font-semibold tracking-tight">{item.title}</h3>
                <p className="mt-3 text-[12px] leading-6 text-[#718087]">{item.copy}</p>
                <div className="mt-7 h-px w-8 bg-[#a9c59a] transition-all group-hover:w-full" />
              </article>)}
            </div>
          </div>
        </section>

        <section id="principles" className="border-y border-[#172a35]/10 bg-[#eaece5]">
          <div className="mx-auto grid max-w-7xl gap-12 px-5 py-20 sm:px-8 lg:grid-cols-[1fr_1fr] lg:items-center lg:py-24">
            <div>
              <div className="text-[11px] font-bold uppercase tracking-[.2em] text-[#668d60]">Our standard</div>
              <h2 className="mt-5 text-4xl font-semibold leading-[1.08] tracking-[-.06em] sm:text-5xl">Interesting patterns deserve <span className="font-serif font-normal italic text-[#668d60]">careful questions.</span></h2>
            </div>
            <div className="space-y-5 text-sm leading-7 text-[#5e6e74]">
              <p>CapitolLens is an independent research concept built around public records. A reported transaction is not proof of wrongdoing. A timing overlap is not proof of causation. Estimated transaction ranges are not exact values.</p>
              <p>We aim to show the original filing, explain how information was connected, and make uncertainty visible. The goal is better public understanding—not accusations, political persuasion, or trade recommendations.</p>
              <div className="flex items-center gap-3 border-t border-[#172a35]/10 pt-5 text-xs font-semibold text-[#284453]"><ShieldCheck size={17} className="text-[#668d60]" /> Source-linked. Methodology-led. Nonpartisan.</div>
            </div>
          </div>
        </section>

        <section id="about" className="mx-auto max-w-7xl px-5 py-24 sm:px-8 sm:py-28">
          <div className="relative overflow-hidden rounded-[2rem] bg-[#172f3d] px-7 py-12 text-white sm:px-12 sm:py-16">
            <div className="pointer-events-none absolute -right-16 -top-24 h-80 w-80 rounded-full border border-white/10" />
            <div className="pointer-events-none absolute -right-2 -top-10 h-52 w-52 rounded-full border border-white/10" />
            <div className="relative max-w-2xl">
              <div className="text-[10px] font-bold uppercase tracking-[.2em] text-lime-200">The public deserves the full picture</div>
              <h2 className="mt-5 text-4xl font-semibold leading-[1.05] tracking-[-.06em] sm:text-5xl">Look beyond the ticker.</h2>
              <p className="mt-5 max-w-lg text-sm leading-7 text-white/65">Explore public disclosures, follow the sources, and ask better questions about the relationship between money and public service.</p>
              <Link to="/app" className="mt-8 inline-flex items-center gap-2 rounded-full bg-lime-200 px-6 py-3.5 text-sm font-bold text-[#1b3440] transition hover:-translate-y-0.5 hover:bg-lime-100">Enter CapitolLens <ArrowRight size={16} /></Link>
            </div>
          </div>
        </section>
      </main>

      <footer className="border-t border-[#172a35]/10 bg-[#f5f4ef]">
        <div className="mx-auto flex max-w-7xl flex-col gap-5 px-5 py-8 sm:px-8 md:flex-row md:items-center md:justify-between">
          <Brand />
          <p className="max-w-xl text-[10px] leading-5 text-[#899397]">CapitolLens is an independent public-record research project. Information may be incomplete or delayed. Nothing on this site is investment advice or an allegation of misconduct.</p>
          <span className="text-[10px] text-[#899397]">© {new Date().getFullYear()} CapitolLens</span>
        </div>
      </footer>
    </div>
  )
}
