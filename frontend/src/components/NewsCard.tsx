import { useState } from 'react'
import { ExternalLink, Newspaper } from 'lucide-react'
import type { Article } from '../api'
import { COLORS } from '../publishers'
import ShareMenu from './ShareMenu'

const fmt = new Intl.DateTimeFormat('en-IN', { day: 'numeric', month: 'short', year: 'numeric', hour: 'numeric', minute: '2-digit', timeZone: 'Asia/Kolkata' })

export default function NewsCard({ a, lead = false }: { a: Article; lead?: boolean }) {
  const [broken, setBroken] = useState(false)
  const color = COLORS[a.source]
  const ext = { href: a.url, target: '_blank', rel: 'noopener noreferrer' }
  return (
    <article data-source={a.source} className={`flex min-w-0 flex-col rounded-2xl border border-line bg-surface ${lead ? 'sm:col-span-2' : ''}`}>
      <a {...ext} tabIndex={-1} aria-hidden="true"
        className={`relative block overflow-hidden rounded-t-2xl ${lead ? 'aspect-[2/1]' : 'aspect-[16/10]'}`}
        style={{ background: `color-mix(in srgb, ${color} 12%, var(--surface))` }}>
        {a.image_url && !broken
          ? <img src={a.image_url} alt="" loading="lazy" referrerPolicy="no-referrer" onError={() => setBroken(true)} className="h-full w-full object-cover" />
          : <span className="flex h-full flex-col items-center justify-center gap-2" style={{ color }}>
              <Newspaper size={34} strokeWidth={1.5} /><span className="text-sm font-medium">{a.publisher}</span>
            </span>}
        <span className="absolute inset-x-0 bottom-0 h-1" style={{ background: color }} />
      </a>
      <div className="flex flex-1 flex-col gap-2 p-4" lang={a.language}>
        <div className="flex items-center justify-between gap-2 text-sm">
          <span className="truncate font-semibold">{a.publisher}</span>
          <span className="shrink-0 rounded-md border border-line px-1.5 text-xs text-muted">{a.language === 'ta' ? 'தமிழ்' : 'English'}</span>
        </div>
        <h3 className={`font-semibold leading-snug ${lead ? 'text-2xl sm:text-3xl' : 'text-lg'}`}>
          <a {...ext} className="decoration-1 underline-offset-4 hover:underline">{a.title}</a>
        </h3>
        {a.description && <p className="line-clamp-3 text-[15px] leading-relaxed text-muted">{a.description}</p>}
        <div className="mt-auto pt-2">
          {a.published_ts
            ? <time className="block text-xs text-muted" dateTime={new Date(a.published_ts * 1000).toISOString()}>{fmt.format(a.published_ts * 1000)} IST</time>
            : <span className="block text-xs text-muted">Date not provided by publisher</span>}
          <div className="mt-3 flex items-center justify-between gap-2">
            <a {...ext} className="flex items-center gap-1.5 rounded-full bg-brand px-3.5 py-1.5 text-sm font-medium text-on-brand hover:opacity-85">
              Read full news <ExternalLink size={14} />
            </a>
            <ShareMenu article={a} />
          </div>
        </div>
      </div>
    </article>
  )
}
