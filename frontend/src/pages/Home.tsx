import { useEffect, useState } from 'react'
import { Link } from 'react-router-dom'
import { api, ApiError } from '../api'
import type { Me } from '../App'
import { ARROW, direction, formatDate, won } from '../format'

type Item = {
  id: number
  code: string
  name: string
  buy_price: number
  quantity: number
  price: number | null
  as_of: string | null
  stale: boolean
  value: number | null
  pnl: number | null
  pnl_rate: number | null
}
type Total = { cost: number; value: number; pnl: number; pnl_rate: number | null; missing: number }
type Summary = { total: Total; items: Item[]; as_of: string | null; stale: boolean }

function Pnl({ pnl, rate }: { pnl: number | null; rate: number | null }) {
  if (pnl === null || rate === null) return <span className="muted">가격 모름</span>
  const dir = direction(pnl)
  return (
    <span className={`change ${dir}`}>
      {ARROW[dir]} {won(Math.abs(pnl))} ({pnl > 0 ? '+' : ''}
      {rate.toFixed(2)}%)
    </span>
  )
}

export default function Home({ me, onLogout }: { me: Me; onLogout: () => void }) {
  const [data, setData] = useState<Summary | null>(null)
  const [error, setError] = useState('')

  useEffect(() => {
    api<Summary>('/summary')
      .then(setData)
      .catch((e) => setError(e instanceof ApiError ? e.message : '불러오지 못했어요'))
  }, [])

  async function logout() {
    await api('/logout', { method: 'POST' }).catch(() => {})
    onLogout()
  }

  return (
    <section>
      <header className="page-head">
        <span className="brand">TickrPilot</span>
        <button type="button" className="link-button" onClick={logout}>
          나가기
        </button>
      </header>
      <p className="muted">{me.username} 님, 안녕하세요</p>

      {error && (
        <p className="error" role="alert">
          {error}
        </p>
      )}
      {!data && !error && <p className="muted">불러오는 중이에요… 처음에는 30초쯤 걸릴 수 있어요.</p>}

      {data && (
        <>
          <div className="card">
            <div className="muted">내 종목 전체</div>
            <div className="big-price">{data.items.length ? won(data.total.value) : '0원'}</div>
            {data.items.length > 0 && <Pnl pnl={data.total.pnl} rate={data.total.pnl_rate} />}
            <p className="muted small-text">
              {data.as_of ? `${formatDate(data.as_of)} 가격 기준` : '가격 기준 날짜 없음'} · 세금·수수료 빼기 전
            </p>
            {data.stale && <p className="notice">업데이트 실패: 마지막으로 받은 가격이에요</p>}
            {data.total.missing > 0 && (
              <p className="notice">가격을 아직 못 받은 종목 {data.total.missing}개는 합계에서 뺐어요</p>
            )}
          </div>

          <div className="card list-card">
            <div className="card-head">
              <h2>내 종목</h2>
              <Link to="/holdings/new" className="text-action">
                + 추가
              </Link>
            </div>
            {data.items.length === 0 && <p className="muted">아직 없어요. 가진 주식을 더해 보세요.</p>}
            <ul className="list">
              {data.items.map((h) => (
                <li key={h.id}>
                  <Link to={`/holdings/${h.id}`} className="list-row holding-row">
                    <div>
                      <div className="row-main">{h.name}</div>
                      <div className="muted small-text">
                        {h.quantity.toLocaleString('ko-KR')}주 · 산 값 {won(h.buy_price)}
                      </div>
                    </div>
                    <div className="right">
                      <div className="row-main">{h.value === null ? '–' : won(h.value)}</div>
                      <Pnl pnl={h.pnl} rate={h.pnl_rate} />
                    </div>
                  </Link>
                </li>
              ))}
            </ul>
          </div>
        </>
      )}

      {me.role === 'admin' && (
        <Link to="/admin" className="card link-card">
          가입 승인 관리 ›
        </Link>
      )}
    </section>
  )
}
