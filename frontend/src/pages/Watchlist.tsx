import { useEffect, useState } from 'react'
import { Link } from 'react-router-dom'
import { api, ApiError } from '../api'
import StockRow from '../components/StockRow'
import { formatDate, marketLabel } from '../format'

type Item = {
  code: string
  name: string
  market: string
  price: number | null
  change: number | null
  change_rate: number | null
  as_of: string | null
  stale: boolean
  provisional: boolean
}

export default function Watchlist() {
  const [items, setItems] = useState<Item[] | null>(null)
  const [error, setError] = useState('')
  const [removing, setRemoving] = useState('')

  useEffect(() => {
    api<{ items: Item[] }>('/watchlist')
      .then((d) => setItems(d.items))
      .catch((e) => setError(e instanceof ApiError ? e.message : '문제가 생겼어요'))
  }, [])

  async function remove(item: Item) {
    if (!window.confirm(`${item.name}을(를) 관심 종목에서 뺄까요?`)) return
    setRemoving(item.code)
    try {
      await api(`/watchlist/${encodeURIComponent(item.code)}`, { method: 'DELETE' })
      setItems((list) => list?.filter((i) => i.code !== item.code) ?? null)
    } catch (e) {
      setError(e instanceof ApiError ? e.message : '문제가 생겼어요')
    } finally {
      setRemoving('')
    }
  }

  const asOf = items?.find((i) => i.as_of)?.as_of ?? null

  return (
    <div>
      <h1>관심 종목</h1>
      <section className="panel">
        {asOf && <p className="muted pad-top">{formatDate(asOf)} 가격 기준</p>}
        {error && (
          <p className="error" role="alert">
            {error}
          </p>
        )}
        {!items && !error && <p className="muted pad">불러오는 중이에요…</p>}
        {items && items.length === 0 && (
          <div className="empty">
            <p className="muted">관심 종목이 없어요. 종목 화면에서 ☆를 눌러 더해 보세요.</p>
            <Link to="/search" className="button-link">
              종목 찾으러 가기
            </Link>
          </div>
        )}
        {items && items.length > 0 && (
          <ul className="rows">
            {items.map((item) => (
              <li key={item.code} className="row-with-action">
                <StockRow
                  code={item.code}
                  name={item.name}
                  price={item.price}
                  rate={item.change_rate}
                  sub={item.stale ? '업데이트 실패 · 마지막 저장값' : marketLabel(item.market)}
                />
                <button
                  type="button"
                  className="ghost"
                  onClick={() => remove(item)}
                  disabled={removing === item.code}
                  aria-label={`${item.name} 관심 종목에서 빼기`}
                >
                  빼기
                </button>
              </li>
            ))}
          </ul>
        )}
      </section>
    </div>
  )
}
