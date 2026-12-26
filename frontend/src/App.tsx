import { useCallback, useEffect, useState } from 'react'
import { Moon, Search, SlidersHorizontal, Sun, X, Zap } from 'lucide-react'
import { getArticles, getSources, type Article, type Filters, type Source } from './api'
import { CATEGORIES, COLORS } from './publishers'
import NewsCard from './components/NewsCard'
import Footer from './components/Footer'
import MobileMenu from './components/MobileMenu'

const EMPTY: Filters = { q: '', source: '', language: '', category: '', from: '', to: '' }
const readUrl = (): Filters => {
  const p = new URLSearchParams(location.search)
  return Object.fromEntries(Object.keys(EMPTY).map(k => [k, p.get(k) ?? ''])) as Filters
}
const grid = 'grid gap-5 sm:grid-cols-2 lg:grid-cols-3'
const Skeleton = () => <div className={grid}>{[0, 1, 2].map(i => <div key={i} className="h-80 animate-pulse rounded-2xl border border-line bg-surface" />)}</div>

function useArticles(params: Record<string, string | number | boolean>, tick: number) {
  const key = JSON.stringify(params)
  const [state, setState] = useState<{ items: Article[]; total: number; pages: number; loading: boolean; error: string }>({ items: [], total: 0, pages: 0, loading: true, error: '' })
  useEffect(() => {
    const c = new AbortController()
    setState(s => ({ ...s, loading: true, error: '' }))
    getArticles(JSON.parse(key), c.signal)
      .then(d => setState({ ...d, loading: false, error: '' }))
      .catch(e => { if (e.name !== 'AbortError') setState({ items: [], total: 0, pages: 0, loading: false, error: String(e.message ?? e) }) })
    return () => c.abort()
  }, [key, tick])
  return state
}

function Section({ title, color, params, tick, onMore, lead = false }: { title: string; color?: string; params: Record<string, string | number | boolean>; tick: number; onMore?: () => void; lead?: boolean }) {
  const { items, loading } = useArticles(params, tick)
  if (!loading && !items.length) return null
  return (
    <section className="mt-12" aria-label={title}>
      <div className="mb-4 flex items-baseline justify-between">
        <h2 className="flex items-center gap-3 text-2xl font-bold">
          {color && <span className="h-6 w-1.5 rounded-full" style={{ background: color }} />}{title}
        </h2>
        {onMore && <button onClick={onMore} className="text-sm font-medium text-muted underline-offset-4 hover:text-ink hover:underline">See all</button>}
      </div>
      {loading && !items.length ? <Skeleton /> : <div className={grid}>{items.map((a, i) => <NewsCard key={a.id} a={a} lead={lead && i === 0} />)}</div>}
    </section>
  )
}

function Results({ f, tick }: { f: Filters; tick: number }) {
  const [page, setPage] = useState(1)
  const { items, total, pages, loading, error } = useArticles({ ...f, page }, tick)
  if (error) return <p role="alert" className="mt-12 text-center text-muted">{error}</p>
  if (loading && !items.length) return <div className="mt-10"><Skeleton /></div>
  if (!items.length) return (
    <div className="mt-16 text-center">
      <h2 className="text-xl font-semibold">No matching news</h2>
      <p className="mt-1 text-muted">Try a shorter search term, another date, or clear a filter.</p>
    </div>
  )
  const btn = 'rounded-full border border-brand bg-surface px-4 py-2 text-sm font-medium text-brand disabled:opacity-40'
  const go = (n: number) => { setPage(n); scrollTo({ top: 0 }) }
  return (
    <section className="mt-10" aria-label="Results">
      <h2 className="mb-4 text-lg text-muted">{total} {total === 1 ? 'article' : 'articles'}</h2>
      <div className={grid}>{items.map(a => <NewsCard key={a.id} a={a} />)}</div>
      {pages > 1 && (
        <nav className="mt-8 flex items-center justify-center gap-3" aria-label="Pagination">
          <button className={btn} disabled={page <= 1} onClick={() => go(page - 1)}>Previous</button>
          <span className="text-sm text-muted">Page {page} of {pages}</span>
          <button className={btn} disabled={page >= pages} onClick={() => go(page + 1)}>Next</button>
        </nav>
      )}
    </section>
  )
}

export default function App() {
  const [f, setF] = useState<Filters>(readUrl)
  const [draft, setDraft] = useState(f.q)
  const [showFilters, setShowFilters] = useState(false)
  const [dark, setDark] = useState(() => document.documentElement.classList.contains('dark'))
  const [sources, setSources] = useState<Source[] | null>(null)
  const [offline, setOffline] = useState(false)
  const [tick, setTick] = useState(0)

  const update = useCallback((patch: Partial<Filters>) => setF(o => ({ ...o, ...patch })), [])

  useEffect(() => {
    const qs = new URLSearchParams(Object.entries(f).filter(([, v]) => v)).toString()
    history.replaceState(null, '', qs ? `?${qs}` : location.pathname)
  }, [f])
  useEffect(() => {
    if (draft === f.q) return
    const t = setTimeout(() => update({ q: draft }), 300)
    return () => clearTimeout(t)
  }, [draft, f.q, update])
  useEffect(() => {
    document.documentElement.classList.toggle('dark', dark)
    try { localStorage.setItem('theme', dark ? 'dark' : 'light') } catch { /* private mode */ }
  }, [dark])
  useEffect(() => {
    const t = setInterval(() => setTick(n => n + 1), 5 * 60_000)
    return () => clearInterval(t)
  }, [])
  useEffect(() => {
    const c = new AbortController()
    getSources(c.signal).then(s => { setSources(s); setOffline(false) })
      .catch(e => { if (e.name !== 'AbortError') setOffline(true) })
    return () => c.abort()
  }, [tick])

  const browsing = !f.q && !f.source && !f.category && !f.from && !f.to
  const lang = f.language
  const extra = [f.source, f.category, f.from, f.to].filter(Boolean).length
  const reset = () => { setDraft(''); setF({ ...EMPTY, language: f.language }) }
  const openSource = (key: string) => { update({ source: key, language: '' }); scrollTo({ top: 0 }) }
  const empty = sources !== null && sources.every(s => s.articles === 0)
  const chip = (on: boolean) => `shrink-0 rounded-full border px-3.5 py-1.5 text-sm font-medium transition-colors ${on ? 'border-brand bg-brand text-on-brand' : 'border-line bg-surface hover:border-brand hover:text-brand'}`
  const field = 'mt-1 w-full rounded-lg border border-line bg-surface px-3 py-2 text-sm text-ink'

  const controls = (
    <>
            <div className="flex rounded-full border border-line bg-page p-1" role="group" aria-label="Language">
              {([['', 'All news'], ['ta', 'தமிழ்'], ['en', 'English']] as const).map(([v, label]) => (
                <button key={v} aria-pressed={lang === v} onClick={() => update({ language: v, source: '' })}
                  className={`rounded-full px-2.5 py-1.5 text-sm font-semibold transition-colors sm:px-3.5 ${lang === v ? 'bg-brand text-on-brand' : 'text-muted hover:text-brand'}`}>{label}</button>
              ))}
            </div>
            <button onClick={() => setDark(!dark)} aria-label={dark ? 'Switch to light mode' : 'Switch to dark mode'}
              className="rounded-full border border-line p-2.5 transition-colors hover:border-brand hover:text-brand">{dark ? <Sun size={18} /> : <Moon size={18} />}</button>
    </>
  )

  return (
    <div className="flex min-h-dvh flex-col">
      <header className="sticky top-0 z-30 border-b border-line bg-surface/90 shadow-sm backdrop-blur-md">
        <div className="mx-auto flex max-w-6xl flex-wrap items-center gap-x-6 gap-y-3 px-4 py-3">
          <a href={location.pathname} className="flex items-center gap-3" aria-label="NEWS TECH TAMIL home">
            <img src="/image/N LOGO PNG.png" alt="" width={48} height={48} className="h-12 w-12 rounded-xl" />
            <span className="flex flex-col gap-1 leading-none">
              <span className="text-3xl font-extrabold tracking-wide">NEWS</span>
              <span className="whitespace-nowrap text-[11px] font-semibold tracking-wider text-muted">TECH TAMIL</span>
            </span>
          </a>
          <label className="order-last flex w-full items-center gap-2 rounded-full border border-line bg-page px-4 shadow-inner transition-all duration-300 hover:border-brand/40 focus-within:border-brand focus-within:bg-surface focus-within:shadow-md focus-within:ring-4 focus-within:ring-brand/15 [&:focus-within>svg]:text-brand md:order-none md:w-auto md:flex-1">
            <Search size={18} className="shrink-0 text-muted transition-colors duration-300" />
            <input type="search" value={draft} onChange={e => setDraft(e.target.value)} maxLength={200}
              placeholder="Search news / செய்திகளைத் தேடுங்கள்" aria-label="Search news"
              className="min-w-0 flex-1 bg-transparent py-2.5 text-[15px] outline-none placeholder:text-muted" />
          </label>
          <MobileMenu active={f.category} tamil={lang === 'ta'} onSelect={key => { update({ category: key }); scrollTo({ top: 0 }) }} />
          <div className="ml-auto hidden items-center gap-2 md:flex">{controls}</div>
        </div>
      </header>
      <div className="border-b border-line bg-surface pt-3">
        <div className="flex items-center justify-between gap-2 px-4 pb-3 md:hidden">{controls}</div>
        <nav className="mx-auto flex max-w-6xl items-center gap-2 overflow-x-auto px-4 pb-3" aria-label="Categories">
          <button className={`${chip(showFilters || extra > 0)} flex items-center gap-1.5`} aria-expanded={showFilters} onClick={() => setShowFilters(!showFilters)}>
            <SlidersHorizontal size={15} /> Filters{extra > 0 && ` (${extra})`}
          </button>
          {CATEGORIES.map(([key, en, ta]) => (
            <button key={key} className={chip(f.category === key)} aria-pressed={f.category === key}
              onClick={() => update({ category: f.category === key ? '' : key })}>{lang === 'ta' ? ta : en}</button>
          ))}
        </nav>
        {showFilters && (
          <div className="pop mx-auto grid max-h-[45dvh] max-w-6xl gap-3 overflow-y-auto px-4 pb-4 text-sm text-muted sm:grid-cols-2 lg:grid-cols-5">
            <label>Publisher
              <select className={field} value={f.source} onChange={e => update({ source: e.target.value, language: '' })}>
                <option value="">All publishers</option>
                {sources?.map(s => <option key={s.key} value={s.key}>{s.name}</option>)}
              </select></label>
            <label>Language
              <select className={field} value={f.language} onChange={e => update({ language: e.target.value, source: '' })}>
                <option value="">Tamil and English</option><option value="ta">Tamil</option><option value="en">English</option>
              </select></label>
            <label>Category
              <select className={field} value={f.category} onChange={e => update({ category: e.target.value })}>
                <option value="">All categories</option>
                {CATEGORIES.map(([k, en]) => <option key={k} value={k}>{en}</option>)}
              </select></label>
            <label>Published from
              <input type="date" className={field} value={f.from} max={f.to || undefined} onChange={e => update({ from: e.target.value })} /></label>
            <label>Published until
              <input type="date" className={field} value={f.to} min={f.from || undefined} onChange={e => update({ to: e.target.value })} /></label>
          </div>
        )}
      </div>

      <main className="mx-auto w-full max-w-6xl flex-1 px-4 pb-16">
        {offline ? (
          <div role="alert" className="mt-16 text-center">
            <h2 className="text-xl font-semibold">Can’t reach the news server</h2>
            <p className="mt-1 text-muted">Check that the backend is running, then try again. Free hosting can take a minute to wake up.</p>
            <button className={`${chip(true)} mt-4`} onClick={() => setTick(n => n + 1)}>Try again</button>
          </div>
        ) : empty ? (
          <div className="mx-auto mt-16 max-w-xl">
            <h2 className="text-2xl font-bold">No news has been collected yet</h2>
            <p className="mt-2 text-muted">A publisher appears here once an authorized feed is configured in the backend. See “Connect the publishers” in the README.</p>
            <ul className="mt-6 divide-y divide-line rounded-2xl border border-line bg-surface">
              {sources!.map(s => (
                <li key={s.key} className="flex items-center gap-3 p-4">
                  <span className="h-8 w-1.5 rounded-full" style={{ background: COLORS[s.key] }} />
                  <a href={s.homepage} target="_blank" rel="noopener noreferrer" className="font-semibold hover:underline">{s.name}</a>
                  <span className="ml-auto text-sm text-muted">{{ not_configured: 'No feed configured', pending: 'Waiting for first refresh', connected: 'Feed returned no articles', error: 'Feed error, see backend log' }[s.state]}</span>
                </li>
              ))}
            </ul>
          </div>
        ) : browsing ? (
          <>
            <Section key={'b' + lang} title={lang === 'ta' ? 'முக்கியச் செய்தி' : 'Breaking news'} color={COLORS.dailythanthi} tick={tick} params={{ breaking: true, language: lang, page_size: 3 }} />
            <Section key={'l' + lang} title="Latest news" tick={tick} lead params={{ language: lang, page_size: 8 }} />
            {lang !== 'en' && <Section title="Tamil press" tick={tick} params={{ language: 'ta', page_size: 6 }} onMore={() => update({ language: 'ta' })} />}
            {lang !== 'ta' && <Section title="English press" tick={tick} params={{ language: 'en', page_size: 6 }} onMore={() => openSource('dtnext')} />}
            {sources?.filter(s => !lang || s.language === lang).map(s => (
              <Section key={s.key} title={s.name} color={COLORS[s.key]} tick={tick} params={{ source: s.key, page_size: 3 }} onMore={() => openSource(s.key)} />
            ))}
          </>
        ) : (
          <>
            <div className="mt-6 flex flex-wrap items-center gap-3">
              {f.source && <span className="flex items-center gap-2 text-2xl font-bold"><Zap size={22} style={{ color: COLORS[f.source] }} />{sources?.find(s => s.key === f.source)?.name}</span>}
              <button onClick={reset} className="flex items-center gap-1 text-sm font-medium text-muted hover:text-ink"><X size={15} /> Clear search and filters</button>
            </div>
            <Results key={JSON.stringify(f)} f={f} tick={tick} />
          </>
        )}
      </main>

      <Footer sources={sources} onCategory={key => { setDraft(''); setF({ ...EMPTY, language: f.language, category: key }); scrollTo({ top: 0 }) }} />
    </div>
  )
}
