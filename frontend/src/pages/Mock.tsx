import { useCallback, useEffect, useState, type FormEvent } from 'react'
import { Link, useSearchParams } from 'react-router-dom'
import { api, ApiError } from '../api'
import AutoOrders from '../components/AutoOrders'
import StockRow, { StockAvatar } from '../components/StockRow'
import { ARROW, direction, formatDate, won } from '../format'

type Position = {
  code: string
  name: string
  quantity: number
  avg_price: number
  price: number | null
  as_of: string | null
  value: number | null
  pnl: number | null
  pnl_rate: number | null
}
type Account = {
  start_cash: number
  cash: number
  stock_value: number
  total: number
  pnl: number
  pnl_rate: number
  missing: number
  positions: Position[]
}
type Trade = { id: number; code: string; name: string; side: 'buy' | 'sell'; price: number; quantity: number; traded_at: string; reason: string }
type Quote = { code: string; name: string; price: number | null; as_of: string | null; provisional: boolean }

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

function OrderForm({ code, onDone }: { code: string; onDone: () => void }) {
  const [quote, setQuote] = useState<Quote | null>(null)
  const [qty, setQty] = useState('1')
  const [message, setMessage] = useState('')
  const [error, setError] = useState('')
  const [busy, setBusy] = useState(false)

  useEffect(() => {
    api<Quote>(`/stocks/${encodeURIComponent(code)}`)
      .then(setQuote)
      .catch((e) => setError(e instanceof ApiError ? e.message : '종목을 불러오지 못했어요'))
  }, [code])

  async function send(side: 'buy' | 'sell', e?: FormEvent) {
    e?.preventDefault()
    const quantity = Number(qty.replace(/[,\s주]/g, ''))
    if (!Number.isInteger(quantity) || quantity <= 0) {
      setError('수량을 숫자로 넣어 주세요')
      return
    }
    setBusy(true)
    setError('')
    setMessage('')
    try {
      const t = await api<{ price: number; quantity: number }>('/mock/orders', {
        method: 'POST',
        body: JSON.stringify({ code, side, quantity }),
      })
      setMessage(`${t.quantity}주를 ${won(t.price)}에 ${side === 'buy' ? '샀어요' : '팔았어요'} (연습)`)
      onDone()
    } catch (err) {
      setError(err instanceof ApiError ? err.message : '주문하지 못했어요')
    } finally {
      setBusy(false)
    }
  }

  if (!quote) return <div className="panel">{error ? <p className="error">{error}</p> : <p className="muted pad">불러오는 중이에요…</p>}</div>
  const amount = quote.price !== null ? quote.price * (Number(qty) || 0) : null

  return (
    <form className="panel form order-panel" onSubmit={(e) => send('buy', e)}>
      <div className="detail-head">
        <StockAvatar code={code} name={quote.name} />
        <div className="detail-title">
          <h2>{quote.name} 연습 주문</h2>
        </div>
      </div>
      <p className="muted">
        {quote.price === null
          ? '가격을 아직 못 받았어요'
          : `${won(quote.price)} · ${formatDate(quote.as_of)} 기준${quote.provisional ? ' (장중이라 바뀔 수 있어요)' : ''}`}
      </p>
      <label htmlFor="mock-qty" className="label">
        수량 (몇 주)
      </label>
      <input id="mock-qty" inputMode="numeric" value={qty} onChange={(e) => setQty(e.target.value)} />
      {amount !== null && <p className="muted">약 {won(amount)}</p>}
      {error && (
        <p className="error" role="alert">
          {error}
        </p>
      )}
      {message && <p className="notice">{message}</p>}
      <div className="two-buttons">
        <button type="submit" className="buy" disabled={busy || quote.price === null}>
          연습으로 사기
        </button>
        <button type="button" className="sell" disabled={busy || quote.price === null} onClick={() => send('sell')}>
          연습으로 팔기
        </button>
      </div>
    </form>
  )
}

export default function Mock() {
  const [params] = useSearchParams()
  const code = params.get('code')
  const [account, setAccount] = useState<Account | null>(null)
  const [trades, setTrades] = useState<Trade[]>([])
  const [error, setError] = useState('')

  const load = useCallback(() => {
    api<Account>('/mock/account')
      .then(setAccount)
      .catch((e) => setError(e instanceof ApiError ? e.message : '불러오지 못했어요'))
    api<{ items: Trade[] }>('/mock/trades')
      .then((r) => setTrades(r.items))
      .catch(() => {})
  }, [])

  useEffect(load, [load])

  const summary = account && (
    <div className="panel">
      <div className="panel-head">
        <h2>연습 자산 전체</h2>
        <span className="tag">실제 돈 아님</span>
      </div>
      <div className="total">
        <div className="total-value">{won(account.total)}</div>
        <div className="total-pnl">
          <Pnl pnl={account.pnl} rate={account.pnl_rate} />
        </div>
      </div>
      <div className="stat-grid">
        <div className="stat">
          <span className="muted">쓸 수 있는 돈</span>
          <b>{won(account.cash)}</b>
        </div>
        <div className="stat">
          <span className="muted">주식 값</span>
          <b>{won(account.stock_value)}</b>
        </div>
      </div>
      <p className="muted pad-top">처음 {won(account.start_cash)}으로 시작 · 세금·수수료 없음</p>
    </div>
  )

  const positions = account && (
    <div className="panel">
      <div className="panel-head">
        <h2>연습으로 가진 주식</h2>
        <Link to="/search" className="text-action">
          + 종목 찾기
        </Link>
      </div>
      {account.positions.length === 0 ? (
        <p className="muted pad">아직 없어요. 종목 화면에서 연습으로 사 보세요.</p>
      ) : (
        <ul className="rows">
          {account.positions.map((p) => (
            <li key={p.code}>
              <StockRow
                code={p.code}
                name={p.name}
                to={`/mock?code=${encodeURIComponent(p.code)}`}
                sub={`${p.quantity.toLocaleString('ko-KR')}주 · 평균 ${won(p.avg_price)}`}
                right={
                  <span className="stock-row-right">
                    <span className="stock-price">{p.value === null ? '–' : won(p.value)}</span>
                    <span className="stock-rate">
                      <Pnl pnl={p.pnl} rate={p.pnl_rate} />
                    </span>
                  </span>
                }
              />
            </li>
          ))}
        </ul>
      )}
    </div>
  )

  const history = trades.length > 0 && (
    <div className="panel">
      <div className="panel-head">
        <h2>최근 거래</h2>
      </div>
      <ul className="rows">
        {trades.map((t) => (
          <li key={t.id} className="stock-row static">
            <StockAvatar code={t.code} name={t.name} />
            <span className="stock-row-main">
              <span className="stock-name">{t.name}</span>
              <span className="stock-sub">
                {formatDate(t.traded_at.slice(0, 10))} · {t.quantity.toLocaleString('ko-KR')}주 · {won(t.price)}
              </span>
            </span>
            <span className={t.side === 'buy' ? 'trade-badge up' : 'trade-badge down'}>
              {t.side === 'buy'
                ? '샀어요'
                : t.reason === 'auto_target'
                  ? '목표가로 팔았어요'
                  : t.reason === 'auto_stop'
                    ? '손절가로 팔았어요'
                    : '팔았어요'}
            </span>
          </li>
        ))}
      </ul>
    </div>
  )

  return (
    <section className="home">
      <h1 className="greeting">모의 투자</h1>
      {error && (
        <p className="error page-error" role="alert">
          {error}
        </p>
      )}
      {!account && !error && <p className="muted pad page-error">불러오는 중이에요…</p>}
      {account && (
        <div className="home-grid mock-grid">
          <div className="home-col">
            {summary}
            {positions}
            {history}
          </div>
          <div className="home-col">
            {code && <OrderForm key={code} code={code} onDone={load} />}
            <AutoOrders positions={account.positions} onChange={load} />
          </div>
        </div>
      )}
    </section>
  )
}
