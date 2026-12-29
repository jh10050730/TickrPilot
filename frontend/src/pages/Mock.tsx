import { useCallback, useEffect, useState, type FormEvent } from 'react'
import { Link, useSearchParams } from 'react-router-dom'
import { api, ApiError } from '../api'
import AutoOrders from '../components/AutoOrders'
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
type Trade = { id: number; name: string; side: 'buy' | 'sell'; price: number; quantity: number; traded_at: string; reason: string }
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

  if (!quote) return <div className="card">{error ? <p className="error">{error}</p> : '불러오는 중이에요…'}</div>
  const amount = quote.price !== null ? quote.price * (Number(qty) || 0) : null

  return (
    <form className="card form" onSubmit={(e) => send('buy', e)}>
      <h2>{quote.name} 연습 주문</h2>
      <p className="muted small-text">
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

  return (
    <section>
      <header className="page-head">
        <h1>모의 투자</h1>
        <span className="tag">실제 돈 아님</span>
      </header>
      {error && (
        <p className="error" role="alert">
          {error}
        </p>
      )}

      {code && <OrderForm code={code} onDone={load} />}

      {account && (
        <div className="card dark">
          <div className="dim">연습 자산 전체</div>
          <div className="big-price">{won(account.total)}</div>
          <Pnl pnl={account.pnl} rate={account.pnl_rate} />
          <div className="two-cells">
            <div>
              <div className="dim small-text">쓸 수 있는 돈</div>
              <div className="row-main">{won(account.cash)}</div>
            </div>
            <div>
              <div className="dim small-text">주식 값</div>
              <div className="row-main">{won(account.stock_value)}</div>
            </div>
          </div>
          <p className="dim small-text">처음 {won(account.start_cash)}으로 시작 · 세금·수수료 없음</p>
        </div>
      )}

      {account && (
        <div className="card list-card">
          <div className="card-head">
            <h2>연습으로 가진 주식</h2>
            <Link to="/search" className="text-action">
              + 종목 찾기
            </Link>
          </div>
          {account.positions.length === 0 && <p className="muted">아직 없어요. 종목 화면에서 연습으로 사 보세요.</p>}
          <ul className="list">
            {account.positions.map((p) => (
              <li key={p.code}>
                <Link to={`/mock?code=${encodeURIComponent(p.code)}`} className="list-row holding-row">
                  <div>
                    <div className="row-main">{p.name}</div>
                    <div className="muted small-text">
                      {p.quantity.toLocaleString('ko-KR')}주 · 평균 {won(p.avg_price)}
                    </div>
                  </div>
                  <div className="right">
                    <div className="row-main">{p.value === null ? '–' : won(p.value)}</div>
                    <Pnl pnl={p.pnl} rate={p.pnl_rate} />
                  </div>
                </Link>
              </li>
            ))}
          </ul>
        </div>
      )}

      {account && <AutoOrders positions={account.positions} onChange={load} />}

      {trades.length > 0 && (
        <div className="card list-card">
          <h2>최근 거래</h2>
          <ul className="list">
            {trades.map((t) => (
              <li key={t.id} className="list-row holding-row">
                <div>
                  <div className="row-main">{t.name}</div>
                  <div className="muted small-text">
                    {formatDate(t.traded_at.slice(0, 10))} · {t.quantity.toLocaleString('ko-KR')}주 · {won(t.price)}
                  </div>
                </div>
                <span className={t.side === 'buy' ? 'change up' : 'change down'}>
                  {t.side === 'buy' ? '샀어요' : t.reason === 'auto_target' ? '목표가로 팔았어요' : t.reason === 'auto_stop' ? '손절가로 팔았어요' : '팔았어요'}
                </span>
              </li>
            ))}
          </ul>
        </div>
      )}
    </section>
  )
}
