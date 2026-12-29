import { useEffect, useState } from 'react'
import { api, ApiError } from '../api'
import { bigWon, formatDate, marketLabel } from '../format'
import StockRow from './StockRow'

type Sort = 'amount' | 'marcap' | 'up' | 'down'
type Item = {
  code: string
  name: string
  market: string
  price: number
  change: number
  change_rate: number
  amount: number
  marcap: number
}
type Data = { sort: Sort; items: Item[]; as_of: string | null; stale: boolean; provisional: boolean }

const TABS: { key: Sort; label: string; sub: (i: Item) => string }[] = [
  { key: 'amount', label: '많이 거래된', sub: (i) => `거래대금 ${bigWon(i.amount)}` },
  { key: 'marcap', label: '큰 회사', sub: (i) => `시가총액 ${bigWon(i.marcap)}` },
  { key: 'up', label: '많이 오른', sub: (i) => marketLabel(i.market) },
  { key: 'down', label: '많이 내린', sub: (i) => marketLabel(i.market) },
]

/** 오늘의 주식 순위 (한국거래소 공식 하루 시세) */
export default function Rankings({ title = '주식 순위', limit = 10 }: { title?: string; limit?: number }) {
  const [sort, setSort] = useState<Sort>('amount')
  const [data, setData] = useState<Data | null>(null)
  const [error, setError] = useState('')

  useEffect(() => {
    let cancelled = false
    api<Data>(`/market/rankings?sort=${sort}&limit=${limit}`)
      .then((d) => {
        if (cancelled) return
        setData(d)
        setError('')
      })
      .catch((e) => !cancelled && setError(e instanceof ApiError ? e.message : '불러오지 못했어요'))
    return () => {
      cancelled = true
    }
  }, [sort, limit])

  const tab = TABS.find((t) => t.key === sort)!
  const shown = data && data.sort === sort ? data : null

  return (
    <section className="panel" aria-labelledby="rank-title">
      <div className="panel-head">
        <h2 id="rank-title">{title}</h2>
        {shown?.as_of && (
          <span className="muted">
            {formatDate(shown.as_of)} {shown.provisional ? '장중' : '종가'} 기준
          </span>
        )}
      </div>
      <div className="tabs" role="tablist" aria-label="순위 기준">
        {TABS.map((t) => (
          <button
            key={t.key}
            type="button"
            role="tab"
            aria-selected={sort === t.key}
            className={sort === t.key ? 'tab active' : 'tab'}
            onClick={() => setSort(t.key)}
          >
            {t.label}
          </button>
        ))}
      </div>
      {error && <p className="error">{error}</p>}
      {shown?.stale && <p className="notice">업데이트 실패: 마지막으로 받은 순위예요</p>}
      {!shown && !error && <p className="muted pad">불러오는 중이에요…</p>}
      {shown && shown.items.length === 0 && <p className="muted pad">보여 줄 종목이 없어요</p>}
      {shown && (
        <ol className="rows">
          {shown.items.map((i, n) => (
            <li key={i.code}>
              <StockRow code={i.code} name={i.name} rank={n + 1} price={i.price} rate={i.change_rate} sub={tab.sub(i)} />
            </li>
          ))}
        </ol>
      )}
    </section>
  )
}
