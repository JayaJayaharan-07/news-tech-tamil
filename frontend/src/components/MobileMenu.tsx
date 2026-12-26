import { useEffect, useState } from 'react'
import { createPortal } from 'react-dom'
import { Clapperboard, Cpu, Globe, Landmark, LayoutGrid, MapPin, Menu, TrendingUp, Trophy, Vote, X, type LucideIcon } from 'lucide-react'
import { CATEGORIES } from '../publishers'

const ICONS: Record<string, LucideIcon> = {
  politics: Vote, tamilnadu: MapPin, cinema: Clapperboard, sports: Trophy, business: TrendingUp,
  technology: Cpu, india: Landmark, world: Globe, other: LayoutGrid,
}

export default function MobileMenu({ active, tamil, onSelect }: { active: string; tamil: boolean; onSelect: (key: string) => void }) {
  const [open, setOpen] = useState(false)

  useEffect(() => {
    if (!open) return
    const key = (e: KeyboardEvent) => { if (e.key === 'Escape') setOpen(false) }
    const wide = matchMedia('(min-width: 768px)')
    const resize = () => { if (wide.matches) setOpen(false) }
    const before = document.body.style.overflow
    document.body.style.overflow = 'hidden'
    document.addEventListener('keydown', key)
    wide.addEventListener('change', resize)
    return () => {
      document.body.style.overflow = before
      document.removeEventListener('keydown', key)
      wide.removeEventListener('change', resize)
    }
  }, [open])

  return (
    <>
      <button onClick={() => setOpen(true)} aria-label="Open news topics" aria-haspopup="dialog" aria-expanded={open}
        className="ml-auto grid h-11 w-11 place-items-center rounded-xl bg-brand text-on-brand shadow-md transition-transform active:scale-90 md:hidden">
        <Menu size={22} />
      </button>
      {open && createPortal(
        <div className="menu-backdrop fixed inset-0 z-50 flex items-center justify-center bg-[#0b1120]/60 p-4 backdrop-blur-sm md:hidden" onClick={() => setOpen(false)}>
          <div role="dialog" aria-modal="true" aria-label="News topics" onClick={e => e.stopPropagation()}
            className="menu-card max-h-[90dvh] w-full max-w-sm overflow-y-auto rounded-3xl border border-line bg-surface p-5 text-ink shadow-2xl">
            <div className="mb-4 flex items-center justify-between">
              <h2 className="text-xl font-bold">{tamil ? 'செய்திப் பிரிவுகள்' : 'News topics'}</h2>
              <button autoFocus onClick={() => setOpen(false)} aria-label="Close" className="rounded-full border border-line p-2 text-brand"><X size={18} /></button>
            </div>
            <ul className="grid grid-cols-3 gap-2.5">
              {CATEGORIES.map(([key, en, ta], i) => {
                const Icon = ICONS[key] ?? LayoutGrid
                return (
                  <li key={key} className="menu-item" style={{ animationDelay: `${80 + i * 35}ms` }}>
                    <button aria-pressed={active === key} onClick={() => { onSelect(active === key ? '' : key); setOpen(false) }}
                      className={`flex h-full w-full flex-col items-center gap-2 rounded-2xl border px-1 py-3.5 text-xs font-semibold transition-all active:scale-95 ${active === key ? 'border-brand bg-brand text-on-brand' : 'border-line bg-page text-ink'}`}>
                      <Icon size={22} className={active === key ? '' : 'text-brand'} />
                      <span className="text-center leading-tight [overflow-wrap:anywhere]">{tamil ? ta : en}</span>
                    </button>
                  </li>
                )
              })}
            </ul>
          </div>
        </div>, document.body)}
    </>
  )
}
