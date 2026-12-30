import { useCallback, useEffect, useState, type FormEvent } from 'react'
import { api, ApiError } from '../api'
import { formatDate, won } from '../format'
import { StockAvatar } from './StockRow'

type AutoOrder = {
  id: number
  code: string
  name: string
  quantity: number
  target_price: number
  stop_price: number
  status: 'active' | 'done' | 'stopped'
  result: string | null
  done_at: string | null
  done_price: number | null
}
type Position = { code: string; name: string; quantity: number }

function statusText(o: AutoOrder): string {
  if (o.status === 'active') return '기다리는 중'
  if (o.result === 'target') return `${formatDate(o.done_at)} 목표가로 팔았어요`
  if (o.result === 'stop') return `${formatDate(o.done_at)} 손절가로 팔았어요`
  if (o.result === 'no_shares') return '가진 주식이 없어 멈췄어요'
  return '멈췄어요'
}

function toNumber(text: string): number {
  return Number(text.replace(/[,\s원주]/g, ''))
}

export default function AutoOrders({ positions, onChange }: { positions: Position[]; onChange: () => void }) {
  const [orders, setOrders] = useState<AutoOrder[]>([])
  const [open, setOpen] = useState(false)
  const [code, setCode] = useState('')
  const [qty, setQty] = useState('')
  const [target, setTarget] = useState('')
  const [stop, setStop] = useState('')
  const [error, setError] = useState('')

  const load = useCallback(() => {
    api<{ items: AutoOrder[] }>('/mock/auto-orders')
      .then((r) => setOrders(r.items))
      .catch(() => {})
  }, [])

  useEffect(load, [load])

  async function create(e: FormEvent) {
    e.preventDefault()
    const body = {
      code: code || positions[0]?.code,
      quantity: toNumber(qty),
      target_price: toNumber(target),
      stop_price: toNumber(stop),
    }
    if (!body.code) return setError('먼저 연습으로 주식을 사 주세요')
    if ([body.quantity, body.target_price, body.stop_price].some((n) => !Number.isInteger(n) || n <= 0)) {
      return setError('수량과 가격을 숫자로 넣어 주세요')
    }
    setError('')
    try {
      await api('/mock/auto-orders', { method: 'POST', body: JSON.stringify(body) })
      setOpen(false)
      setQty('')
      setTarget('')
      setStop('')
      load()
    } catch (err) {
      setError(err instanceof ApiError ? err.message : '만들지 못했어요')
    }
  }

  async function cancel(o: AutoOrder) {
    if (!window.confirm(`${o.name} 자동주문을 멈출까요?`)) return
    await api(`/mock/auto-orders/${o.id}`, { method: 'DELETE' }).catch(() => {})
    load()
    onChange()
  }

  return (
    <div className="panel">
      <div className="panel-head">
        <h2>자동 주문</h2>
      </div>
      <p className="muted pad-top">
        장이 끝난 뒤 확정된 가격을 보고 처리해요. 하루에 목표가와 손절가에 둘 다 닿으면 손절가로 팔아요.
      </p>
      <ul className="rows">
        {orders.map((o) => (
          <li key={o.id} className="stock-row static auto-item">
            <StockAvatar code={o.code} name={o.name} />
            <span className="stock-row-main">
              <span className="stock-name">
                {o.name} {o.quantity.toLocaleString('ko-KR')}주
              </span>
              <span className="stock-sub">
                목표 <b className="up">{won(o.target_price)}</b> · 손절 <b className="down">{won(o.stop_price)}</b>
              </span>
              <span className={o.status === 'active' ? 'tag active-tag' : 'tag'}>{statusText(o)}</span>
            </span>
            {o.status === 'active' && (
              <button type="button" className="ghost" onClick={() => cancel(o)}>
                멈추기
              </button>
            )}
          </li>
        ))}
      </ul>

      {!open && (
        <button type="button" className="secondary" onClick={() => setOpen(true)} disabled={positions.length === 0}>
          {positions.length === 0 ? '연습으로 산 주식이 있어야 만들 수 있어요' : '+ 자동 주문 만들기'}
        </button>
      )}
      {open && (
        <form className="form" onSubmit={create}>
          <label htmlFor="ao-code" className="label">
            종목
          </label>
          <select id="ao-code" value={code || positions[0]?.code} onChange={(e) => setCode(e.target.value)}>
            {positions.map((p) => (
              <option key={p.code} value={p.code}>
                {p.name} ({p.quantity}주 가짐)
              </option>
            ))}
          </select>
          <label htmlFor="ao-qty" className="label">
            팔 수량 (몇 주)
          </label>
          <input id="ao-qty" inputMode="numeric" value={qty} onChange={(e) => setQty(e.target.value)} />
          <label htmlFor="ao-target" className="label">
            목표가 (이 가격까지 오르면 팔기)
          </label>
          <input id="ao-target" inputMode="numeric" value={target} onChange={(e) => setTarget(e.target.value)} />
          <label htmlFor="ao-stop" className="label">
            손절가 (이 가격까지 내리면 팔기)
          </label>
          <input id="ao-stop" inputMode="numeric" value={stop} onChange={(e) => setStop(e.target.value)} />
          {error && (
            <p className="error" role="alert">
              {error}
            </p>
          )}
          <button type="submit" className="primary">
            자동 주문 걸기
          </button>
          <button type="button" className="secondary" onClick={() => setOpen(false)}>
            그만두기
          </button>
        </form>
      )}
    </div>
  )
}
