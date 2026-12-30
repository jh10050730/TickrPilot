import ThemeToggle from '../components/ThemeToggle'
import { useEffect, useState } from 'react'
import { Link } from 'react-router-dom'
import { api, ApiError } from '../api'
import type { Me } from '../App'
import Rankings from '../components/Rankings'
import StockRow from '../components/StockRow'
import { direction, formatDate, pnlText, won } from '../format'

type Holding = {
  id: number
  code: string
  name: string
  buy_price: number
  quantity: number
  price: number | null
  value: number | null
  pnl: number | null
  pnl_rate: number | null
}
type Summary = {
  total: { cost: number; value: number; pnl: number; pnl_rate: number | null; missing: number }
  items: Holding[]
  as_of: string | null
  stale: boolean
}
type WatchItem = { code: string; name: string; price: number | null; change_rate: number | null }
type MockAccount = { total: number; pnl: number; pnl_rate: number }

export default function Home({ me, onLogout }: { me: Me; onLogout: () => void }) {
  const [summary, setSummary] = useState<Summary | null>(null)
  const [watch, setWatch] = useState<WatchItem[] | null>(null)
  const [mock, setMock] = useState<MockAccount | null>(null)
  const [error, setError] = useState('')

  useEffect(() => {
    api<Summary>('/summary')
      .then(setSummary)
      .catch((e) => setError(e instanceof ApiError ? e.message : '불러오지 못했어요'))
    api<{ items: WatchItem[] }>('/watchlist')
      .then((r) => setWatch(r.items))
      .catch(() => setWatch([]))
    api<MockAccount>('/mock/account')
      .then(setMock)
      .catch(() => {})
  }, [])

  const has = summary && summary.items.length > 0

  return (
    <div className="home">
      <header className="page-head mobile-only">
        <span className="brand">TickrPilot</span>
        <span className="head-actions">
          <ThemeToggle className="icon-only" />
          <button type="button" className="link-button" onClick={onLogout}>
            나가기
          </button>
        </span>
      </header>
      <h1 className="greeting">{me.name} 님, 안녕하세요</h1>

      <div className="home-grid">
        <div className="home-col">
          <section className="panel">
            <div className="panel-head">
              <h2>내 종목</h2>
              <Link to="/holdings/new" className="text-action">
                + 추가
              </Link>
            </div>
            {error && <p className="error">{error}</p>}
            {!summary && !error && <p className="muted pad">불러오는 중이에요… 처음에는 30초쯤 걸릴 수 있어요.</p>}
            {summary && !has && (
              <div className="empty">
                <p className="muted">아직 없어요. 가진 주식을 더해 보세요.</p>
                <Link to="/holdings/new" className="button-link">
                  내 종목 더하기
                </Link>
              </div>
            )}
            {summary && has && (
              <>
                <div className="total">
                  <div className="total-value">{won(summary.total.value)}</div>
                  <div className={`total-pnl ${direction(summary.total.pnl)}`}>
                    {pnlText(summary.total.pnl, summary.total.pnl_rate)}
                  </div>
                  <div className="muted small">
                    {formatDate(summary.as_of)} 가격 기준 · 세금·수수료 빼기 전
                  </div>
                  {summary.stale && <p className="notice">업데이트 실패: 마지막으로 받은 가격이에요</p>}
                  {summary.total.missing > 0 && (
                    <p className="notice">가격을 아직 못 받은 종목 {summary.total.missing}개는 합계에서 뺐어요</p>
                  )}
                </div>
                <ul className="rows">
                  {summary.items.map((h) => (
                    <li key={h.id}>
                      <StockRow
                        code={h.code}
                        name={h.name}
                        to={`/holdings/${h.id}`}
                        sub={`${h.quantity.toLocaleString('ko-KR')}주 · 산 값 ${won(h.buy_price)}`}
                        right={
                          <span className="stock-row-right">
                            <span className="stock-price">{h.value === null ? '–' : won(h.value)}</span>
                            <span className={`stock-rate ${direction(h.pnl)}`}>{pnlText(h.pnl, h.pnl_rate)}</span>
                          </span>
                        }
                      />
                    </li>
                  ))}
                </ul>
              </>
            )}
          </section>

          <section className="panel">
            <div className="panel-head">
              <h2>관심 종목</h2>
              <Link to="/watchlist" className="text-action">
                전체 보기
              </Link>
            </div>
            {watch === null && <p className="muted pad">불러오는 중이에요…</p>}
            {watch && watch.length === 0 && <p className="muted pad">종목 화면에서 ☆를 눌러 더해 보세요.</p>}
            {watch && watch.length > 0 && (
              <ul className="rows">
                {watch.slice(0, 5).map((w) => (
                  <li key={w.code}>
                    <StockRow code={w.code} name={w.name} price={w.price} rate={w.change_rate} />
                  </li>
                ))}
              </ul>
            )}
          </section>

          {mock && (
            <Link to="/mock" className="panel mock-banner">
              <span>
                <span className="muted">모의 투자 (연습용 돈)</span>
                <span className="mock-total">{won(mock.total)}</span>
              </span>
              <span className={`stock-rate ${direction(mock.pnl)}`}>{pnlText(mock.pnl, mock.pnl_rate)}</span>
            </Link>
          )}

          {me.role === 'admin' && (
            <Link to="/admin" className="panel link-panel">
              가입 승인 관리 ›
            </Link>
          )}
        </div>

        <div className="home-col">
          <Rankings title="오늘의 주식 순위" limit={10} />
        </div>
      </div>
    </div>
  )
}
