import { useEffect, useRef, useState } from 'react'
import { Check, Facebook, Link2, MessageCircle, Send, Share2, Smartphone } from 'lucide-react'
import type { Article } from '../api'

async function copy(text: string): Promise<boolean> {
  try { await navigator.clipboard.writeText(text); return true } catch { /* try the legacy path */ }
  const t = document.createElement('textarea')
  t.value = text; t.style.position = 'fixed'; t.style.opacity = '0'
  document.body.appendChild(t); t.select()
  const ok = document.execCommand('copy'); t.remove(); return ok
}

export default function ShareMenu({ article }: { article: Article }) {
  const [open, setOpen] = useState(false)
  const [below, setBelow] = useState(false)
  const [msg, setMsg] = useState<'' | 'copied' | 'failed'>('')
  const root = useRef<HTMLDivElement>(null)

  useEffect(() => {
    if (!open) { setMsg(''); return }
    const down = (e: PointerEvent) => { if (!root.current?.contains(e.target as Node)) setOpen(false) }
    const key = (e: KeyboardEvent) => { if (e.key === 'Escape') setOpen(false) }
    document.addEventListener('pointerdown', down); document.addEventListener('keydown', key)
    return () => { document.removeEventListener('pointerdown', down); document.removeEventListener('keydown', key) }
  }, [open])

  const u = encodeURIComponent(article.url), t = encodeURIComponent(article.title)
  const links = [
    { label: 'WhatsApp', Icon: MessageCircle, href: `https://wa.me/?text=${t}%20${u}` },
    { label: 'Facebook', Icon: Facebook, href: `https://www.facebook.com/sharer/sharer.php?u=${u}` },
    { label: 'Telegram', Icon: Send, href: `https://t.me/share/url?url=${u}&text=${t}` },
  ]
  const item = 'flex w-full items-center gap-3 rounded-lg px-3 py-2 text-left text-sm hover:bg-page'
  const native = typeof navigator !== 'undefined' && 'share' in navigator

  return (
    <div ref={root} className="relative">
      <button onClick={() => {
        // open downward when there isn't room between the button and the sticky header
        const header = document.querySelector('header')?.getBoundingClientRect().bottom ?? 0
        setBelow((root.current?.getBoundingClientRect().top ?? 999) - header < 270)
        setOpen(!open)
      }} aria-expanded={open} aria-label={`Share: ${article.title}`}
        className="flex items-center gap-1.5 rounded-full border border-brand/40 px-3 py-1.5 text-sm font-medium text-brand transition-colors hover:border-brand hover:bg-brand/10">
        <Share2 size={15} /> Share
      </button>
      {open && (
        <div className={`pop absolute ${below ? 'top-full mt-2' : 'bottom-full mb-2'} right-0 z-20 w-52 rounded-xl border border-line bg-surface p-1.5 shadow-xl`}>
          {native && (
            <button className={item} onClick={() => navigator.share({ title: article.title, url: article.url })
              .then(() => setOpen(false)).catch(() => { /* dismissed: keep the other options visible */ })}>
              <Smartphone size={17} /> Share via device
            </button>
          )}
          {links.map(({ label, Icon, href }) => (
            <a key={label} className={item} href={href} target="_blank" rel="noopener noreferrer" onClick={() => setOpen(false)}>
              <Icon size={17} /> {label}
            </a>
          ))}
          <button className={item} onClick={async () => setMsg((await copy(article.url)) ? 'copied' : 'failed')}>
            {msg === 'copied' ? <Check size={17} /> : <Link2 size={17} />}
            <span aria-live="polite">{msg === 'copied' ? 'Link copied' : msg === 'failed' ? 'Could not copy' : 'Copy link'}</span>
          </button>
          {msg === 'failed' && <p className="select-all break-all px-3 pb-2 text-xs text-muted">{article.url}</p>}
        </div>
      )}
    </div>
  )
}
