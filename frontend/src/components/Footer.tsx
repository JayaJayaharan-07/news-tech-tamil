import { ArrowUp, Facebook, Instagram, Linkedin, MessageCircle, Send, Twitter, Youtube } from 'lucide-react'
import type { Source } from '../api'
import { CATEGORIES, COLORS } from '../publishers'
import { site } from '../site'

const SOCIAL = [
  ['instagram', 'Instagram', Instagram], ['facebook', 'Facebook', Facebook], ['youtube', 'YouTube', Youtube],
  ['x', 'X', Twitter], ['whatsapp', 'WhatsApp', MessageCircle], ['telegram', 'Telegram', Send], ['linkedin', 'LinkedIn', Linkedin],
] as const

export default function Footer({ sources, onCategory }: { sources: Source[] | null; onCategory: (key: string) => void }) {
  const icon = 'grid h-10 w-10 place-items-center rounded-full border border-white/15 bg-white/5 text-[#c9d9f0]'
  const link = 'text-[#b8c6dc] transition-colors hover:text-white'
  return (
    <footer className="relative overflow-hidden bg-gradient-to-br from-[#2d3748] via-[#1d3353] to-[#24456e] text-white">
      <div className="absolute inset-x-0 top-0 h-px bg-gradient-to-r from-transparent via-[#a9c1e2] to-transparent" />
      <div className="pointer-events-none absolute -right-24 -top-32 h-80 w-80 rounded-full bg-[#a9c1e2]/10 blur-3xl" />
      <div className="relative mx-auto grid max-w-6xl grid-cols-2 gap-x-6 gap-y-10 px-4 py-12 md:grid-cols-[1.5fr_1fr_1fr] md:gap-x-12">
        <div className="col-span-2 md:col-span-1">
          <div className="flex items-center gap-3">
            <img src={site.footerLogo} alt="" width={64} height={64} className="h-16 w-16 rounded-2xl object-cover shadow-lg ring-1 ring-white/20" />
            <span className="flex flex-col gap-1.5 leading-none">
              <span className="text-4xl font-extrabold tracking-wide">NEWS</span>
              <span className="text-xs font-semibold tracking-wider text-[#a9c1e2]">TECH TAMIL</span>
            </span>
          </div>
          <p className="mt-5 max-w-xs leading-relaxed text-[#b8c6dc]">{site.tagline}</p>
          <ul className="mt-6 flex flex-wrap gap-2.5">
            {SOCIAL.map(([key, label, Icon]) => (
              <li key={key}>
                {site.social[key]
                  ? <a href={site.social[key]} target="_blank" rel="noopener noreferrer" aria-label={label} title={label}
                      className={`${icon} transition-all duration-300 hover:-translate-y-1 hover:bg-[#a9c1e2] hover:text-[#1d3353]`}><Icon size={18} /></a>
                  : <span role="img" aria-label={label} title={label} className={icon}><Icon size={18} /></span>}
              </li>
            ))}
          </ul>
        </div>
        <div>
          <h2 className="text-lg font-semibold">Publishers</h2>
          <ul className="mt-4 space-y-3 text-sm">
            {sources?.map(s => (
              <li key={s.key}>
                <a href={s.homepage} target="_blank" rel="noopener noreferrer" className={`${link} flex items-center gap-2.5`}>
                  <span className="h-2 w-2 shrink-0 rounded-full" style={{ background: COLORS[s.key] }} />{s.name}
                </a>
              </li>
            ))}
          </ul>
        </div>
        <div>
          <h2 className="text-lg font-semibold">Categories</h2>
          <ul className="mt-4 space-y-3 text-sm">
            {CATEGORIES.filter(([k]) => k !== 'other').map(([key, en]) => (
              <li key={key}><button className={link} onClick={() => onCategory(key)}>{en}</button></li>
            ))}
          </ul>
        </div>
      </div>
      <div className="relative border-t border-white/10">
        <div className="mx-auto flex max-w-6xl flex-col gap-4 px-4 py-5 text-xs text-[#a3b3cc] md:flex-row md:items-center md:justify-between">
          <p className="max-w-3xl leading-relaxed">© {new Date().getFullYear()} NEWS TECH TAMIL. Headlines and excerpts link to the original articles. All articles, images and trademarks belong to their publishers. NEWS TECH TAMIL is not affiliated with them.</p>
          <button onClick={() => scrollTo({ top: 0, behavior: 'smooth' })}
            className="flex shrink-0 items-center gap-1.5 self-start rounded-full border border-white/15 px-3.5 py-2 text-white transition-colors hover:bg-white/10 md:self-auto">
            Back to top <ArrowUp size={14} />
          </button>
        </div>
      </div>
    </footer>
  )
}
