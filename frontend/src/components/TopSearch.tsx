import { useEffect, useRef, useState } from 'react'
import { useLocation, useNavigate } from 'react-router-dom'
import { api } from '../api'
import { marketLabel } from '../format'
import { StockAvatar } from './StockRow'

type Item = { code: string; name: string; market: string }

/** 데스크톱 위쪽 검색창 (휴대폰에서는 CSS로 숨기고 검색 탭을 쓴다) */
export default function TopSearch() {
  const [q, setQ] = useState('')
  const [items, setItems] = useState<Item[]>([])
  const [open, setOpen] = useState(false)
  const navigate = useNavigate()
  const location = useLocation()
  const box = useRef<HTMLDivElement>(null)

  useEffect(() => {
    const text = q.trim()
    if (!text) return
    const t = setTimeout(() => {
      api<{ items: Item[] }>(`/stocks/search?q=${encodeURIComponent(text)}`)
        .then((r) => setItems(r.items.slice(0, 8)))
        .catch(() => setItems([]))
    }, 250)
    return () => clearTimeout(t)
  }, [q])

  useEffect(() => {
    function close(e: MouseEvent) {
      if (box.current && !box.current.contains(e.target as Node)) setOpen(false)
    }
    document.addEventListener('mousedown', close)
    return () => document.removeEventListener('mousedown', close)
  }, [])

  function go(code: string) {
    setOpen(false)
    setQ('')
    navigate(`/stock/${encodeURIComponent(code)}`)
  }

  if (location.pathname === '/search') return null
  const shown = q.trim() ? items : []

  return (
    <div className="top-search" ref={box}>
      <svg width="22" height="22" viewBox="0 0 24 24" fill="none" stroke="currentColor" strokeWidth="2" aria-hidden="true">
        <circle cx="11" cy="11" r="7" />
        <path d="M20 20l-4-4" />
      </svg>
      <input
        type="search"
        aria-label="종목 검색"
        placeholder="종목 이름이나 번호로 찾기"
        value={q}
        onFocus={() => setOpen(true)}
        onChange={(e) => {
          setQ(e.target.value)
          setOpen(true)
        }}
        onKeyDown={(e) => {
          if (e.key === 'Enter' && shown[0]) go(shown[0].code)
          if (e.key === 'Escape') setOpen(false)
        }}
      />
      {open && shown.length > 0 && (
        <ul className="suggest">
          {shown.map((s) => (
            <li key={s.code}>
              <button type="button" onClick={() => go(s.code)}>
                <StockAvatar code={s.code} name={s.name} size={36} />
                <span className="stock-name">{s.name}</span>
                <span className="muted">
                  {marketLabel(s.market)} · {s.code}
                </span>
              </button>
            </li>
          ))}
        </ul>
      )}
    </div>
  )
}
