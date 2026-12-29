import { useEffect, useState } from 'react'
import { Link } from 'react-router-dom'
import { api, ApiError } from '../api'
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

  // 검색칸을 비우면 이전 결과와 오류를 숨긴다
  const hasQuery = q.trim() !== ''
  const result = hasQuery ? lastResult : null
  const error = hasQuery ? lastError : ''
  const loading = hasQuery && busy

  return (
    <section>
      <h1>검색</h1>
      <label htmlFor="q" className="label">
        종목 이름이나 번호
      </label>
      <input
        id="q"
        type="search"
        placeholder="예: 삼성전자, 005930"
        value={q}
        onChange={(e) => setQ(e.target.value)}
        autoComplete="off"
        enterKeyHint="search"
      />

      {loading && <p className="muted">찾는 중이에요…</p>}
      {error && (
        <p className="error" role="alert">
          {error}
        </p>
      )}

      {result && result.stale && (
        <p className="notice" role="status">
          업데이트 실패 — 종목 목록은 {formatDate(result.as_of)} 기준 마지막 저장값이에요
        </p>
      )}

      {result && !loading && result.items.length === 0 && (
        <p className="muted">찾는 종목이 없어요</p>
      )}

      {result && result.items.length > 0 && (
        <ul className="list">
          {result.items.map((item) => (
            <li key={item.code}>
              <Link to={`/stock/${item.code}`} className="list-row">
                <span className="row-main">{item.name}</span>
                <span className="row-sub">
                  {item.code} · {marketLabel(item.market)}
                </span>
              </Link>
            </li>
          ))}
        </ul>
      )}
    </section>
  )
}
