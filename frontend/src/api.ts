export type Article = {
  id: number; source: string; publisher: string; language: 'ta' | 'en'
  title: string; description: string; url: string; image_url: string | null
  category: string; is_breaking: boolean; published_ts: number | null
}
export type Page = { items: Article[]; total: number; page: number; pages: number }
export type Source = {
  key: string; name: string; language: 'ta' | 'en'; homepage: string
  state: 'connected' | 'pending' | 'error' | 'not_configured'; articles: number
}
export type Filters = {
  q: string; source: string; language: string; category: string; from: string; to: string
}

const BASE = (import.meta.env.VITE_API_URL ?? '').replace(/\/$/, '')

async function get<T>(path: string, signal?: AbortSignal): Promise<T> {
  const r = await fetch(BASE + path, { signal })
  if (!r.ok) throw new Error((await r.json().catch(() => null))?.detail ?? `Request failed (${r.status})`)
  return r.json()
}

export function getArticles(params: Record<string, string | number | boolean>, signal?: AbortSignal) {
  const qs = new URLSearchParams()
  for (const [k, v] of Object.entries(params)) if (v !== '' && v !== false) qs.set(k, String(v))
  return get<Page>(`/api/articles?${qs}`, signal)
}
export const getSources = (signal?: AbortSignal) => get<Source[]>('/api/sources', signal)
