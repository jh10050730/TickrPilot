import { useEffect, useState } from 'react'
import { api, ApiError } from '../api'
import Rankings from '../components/Rankings'
import StockRow from '../components/StockRow'
import { formatDate, marketLabel } from '../format'

type Item = { code: string; name: string; market: string }
type Result = { items: Item[]; as_of: string | null; stale: boolean }

export default function Search() {
  const [q, setQ] = useState('')
  const [lastResult, setResult] = useState<Result | null>(null)
  const [lastError, setError] = useState('')
  const [busy, setLoading] = useState(false)

  useEffect(() => {
    const text = q.trim()
    if (!text) return
    let cancelled = false
    // 글자를 다 칠 때까지 잠깐 기다렸다가 찾는다
    const timer = setTimeout(async () => {
      setLoading(true)
      try {
        const data = await api<Result>(`/stocks/search?q=${encodeURIComponent(text)}`)
        if (!cancelled) {
          setResult(data)
          setError('')
        }
      } catch (err) {
        if (!cancelled) setError(err instanceof ApiError ? err.message : '문제가 생겼어요')
      } finally {
        if (!cancelled) setLoading(false)
      }
    }, 300)
    return () => {
      cancelled = true
      clearTimeout(timer)
    }
  }, [q])

  // 검색칸을 비우면 이전 결과를 숨기고 순위를 보여 준다
  const hasQuery = q.trim() !== ''
  const result = hasQuery ? lastResult : null
  const error = hasQuery ? lastError : ''
  const loading = hasQuery && busy

  return (
    <div className="search-page">
      <h1>검색</h1>
      <div className="search-box">
        <svg width="24" height="24" viewBox="0 0 24 24" fill="none" stroke="currentColor" strokeWidth="2" aria-hidden="true">
          <circle cx="11" cy="11" r="7" />
          <path d="M20 20l-4-4" />
        </svg>
        <input
          id="q"
          type="search"
          aria-label="종목 이름이나 번호"
          placeholder="종목 이름이나 번호 (예: 삼성전자)"
          value={q}
          onChange={(e) => setQ(e.target.value)}
          autoComplete="off"
          enterKeyHint="search"
        />
      </div>

      {!hasQuery && <Rankings title="지금 많이 보는 종목" limit={20} />}

      {hasQuery && (
        <section className="panel">
          {loading && <p className="muted pad">찾는 중이에요…</p>}
          {error && (
            <p className="error" role="alert">
              {error}
            </p>
          )}
          {result?.stale && (
            <p className="notice" role="status">
              업데이트 실패 — 종목 목록은 {formatDate(result.as_of)} 기준 마지막 저장값이에요
            </p>
          )}
          {result && !loading && result.items.length === 0 && <p className="muted pad">찾는 종목이 없어요</p>}
          {result && result.items.length > 0 && (
            <ul className="rows">
              {result.items.map((item) => (
                <li key={item.code}>
                  <StockRow
                    code={item.code}
                    name={item.name}
                    sub={`${marketLabel(item.market)} · ${item.code}`}
                    right={<span className="chevron" aria-hidden="true">›</span>}
                  />
                </li>
              ))}
            </ul>
          )}
        </section>
      )}
    </div>
  )
}
