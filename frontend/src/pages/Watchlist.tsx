import { useEffect, useState } from 'react'
import { Link } from 'react-router-dom'
import { api, ApiError } from '../api'
import PriceChange from '../components/PriceChange'
import { formatDate, won } from '../format'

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

  return (
    <section>
      <h1>관심</h1>
      {error && (
        <p className="error" role="alert">
          {error}
        </p>
      )}
      {!items && !error && <p className="muted">불러오는 중이에요…</p>}
      {items && items.length === 0 && (
        <p className="muted">
          관심 종목이 없어요. <Link to="/search">검색</Link>에서 종목을 열고 "관심 추가"를 눌러
          보세요.
        </p>
      )}
      {items && items.length > 0 && (
        <ul className="list">
          {items.map((item) => (
            <li key={item.code} className="watch-row">
              <Link to={`/stock/${item.code}`} className="list-row">
                <span className="row-main">{item.name}</span>
                {item.price === null ? (
                  <span className="muted">가격 정보 없음</span>
                ) : (
                  <>
                    <span className="row-price">
                      {won(item.price)}{' '}
                      <span className="row-sub">({formatDate(item.as_of)} 기준)</span>
                    </span>
                    <PriceChange change={item.change} rate={item.change_rate} />
                  </>
                )}
                {item.stale && <span className="stale-tag">업데이트 실패 · 마지막 저장값</span>}
              </Link>
              <button
                type="button"
                className="secondary small"
                onClick={() => remove(item)}
                disabled={removing === item.code}
              >
                빼기
              </button>
            </li>
          ))}
        </ul>
      )}
    </section>
  )
}
