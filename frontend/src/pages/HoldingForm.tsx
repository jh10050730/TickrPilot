import { useEffect, useState, type FormEvent } from 'react'
import { Link, useNavigate, useParams } from 'react-router-dom'
import { api, ApiError } from '../api'
import { marketLabel } from '../format'
import { StockAvatar } from '../components/StockRow'

type Stock = { code: string; name: string; market: string }
type Holding = Stock & { id: number; buy_price: number; quantity: number }

function toNumber(text: string): number {
  return Number(text.replace(/[,\s원주]/g, ''))
}

/** 내 종목 추가(/holdings/new)와 고치기(/holdings/:id) */
export default function HoldingForm() {
  const { id } = useParams()
  const isNew = id === 'new'
  const navigate = useNavigate()

  const [stock, setStock] = useState<Stock | null>(null)
  const [query, setQuery] = useState('')
  const [results, setResults] = useState<Stock[]>([])
  const [price, setPrice] = useState('')
  const [qty, setQty] = useState('')
  const [error, setError] = useState('')
  const [busy, setBusy] = useState(false)

  useEffect(() => {
    if (isNew) return
    api<{ items: Holding[] }>('/holdings')
      .then((r) => {
        const h = r.items.find((x) => String(x.id) === id)
        if (!h) {
          setError('내 종목에 없어요')
          return
        }
        setStock(h)
        setPrice(String(h.buy_price))
        setQty(String(h.quantity))
      })
      .catch((e) => setError(e instanceof ApiError ? e.message : '불러오지 못했어요'))
  }, [id, isNew])

  useEffect(() => {
    const q = query.trim()
    if (!isNew || stock || !q) return
    const t = setTimeout(() => {
      api<{ items: Stock[] }>(`/stocks/search?q=${encodeURIComponent(q)}`)
        .then((r) => setResults(r.items.slice(0, 8)))
        .catch(() => setResults([]))
    }, 300)
    return () => clearTimeout(t)
  }, [query, isNew, stock])

  async function save(e: FormEvent) {
    e.preventDefault()
    const buy_price = toNumber(price)
    const quantity = toNumber(qty)
    if (!stock) return setError('종목을 골라 주세요')
    if (!Number.isInteger(buy_price) || buy_price <= 0) return setError('산 가격을 숫자로 넣어 주세요')
    if (!Number.isInteger(quantity) || quantity <= 0) return setError('수량을 숫자로 넣어 주세요')
    setBusy(true)
    setError('')
    try {
      if (isNew) {
        await api('/holdings', { method: 'POST', body: JSON.stringify({ code: stock.code, buy_price, quantity }) })
      } else {
        await api(`/holdings/${id}`, { method: 'PUT', body: JSON.stringify({ buy_price, quantity }) })
      }
      navigate('/')
    } catch (err) {
      setError(err instanceof ApiError ? err.message : '저장하지 못했어요')
    } finally {
      setBusy(false)
    }
  }

  async function remove() {
    if (!stock || !window.confirm(`${stock.name}을(를) 내 종목에서 지울까요?`)) return
    try {
      await api(`/holdings/${id}`, { method: 'DELETE' })
      navigate('/')
    } catch (err) {
      setError(err instanceof ApiError ? err.message : '지우지 못했어요')
    }
  }

  const showResults = isNew && !stock && query.trim() !== ''

  return (
    <section className="narrow-page">
      <Link to="/" className="back-link">
        ‹ 홈
      </Link>
      <h1 className="greeting">{isNew ? '내 종목 더하기' : '내 종목 고치기'}</h1>

      <form onSubmit={save} className="panel form">
        <p className="muted pad-top">증권 계좌번호나 비밀번호는 넣지 않아요. 산 가격과 수량만 적어요.</p>
        <span className="label">종목</span>
        {stock ? (
          <div className="picked">
            <StockAvatar code={stock.code} name={stock.name} />
            <div className="stock-row-main">
              <span className="stock-name">{stock.name}</span>
              <span className="stock-sub">
                {marketLabel(stock.market)} · {stock.code}
              </span>
            </div>
            {isNew && (
              <button type="button" className="ghost" onClick={() => setStock(null)}>
                바꾸기
              </button>
            )}
          </div>
        ) : (
          <>
            <input
              aria-label="종목 이름이나 코드"
              placeholder="이름이나 코드로 찾기"
              value={query}
              onChange={(e) => setQuery(e.target.value)}
            />
            {showResults && (
              <ul className="rows">
                {results.map((s) => (
                  <li key={s.code}>
                    <button type="button" className="pick-row" onClick={() => setStock(s)}>
                      <StockAvatar code={s.code} name={s.name} />
                      <span className="stock-row-main">
                        <span className="stock-name">{s.name}</span>
                        <span className="stock-sub">
                          {marketLabel(s.market)} · {s.code}
                        </span>
                      </span>
                    </button>
                  </li>
                ))}
              </ul>
            )}
          </>
        )}

        <label htmlFor="price" className="label">
          산 가격 (1주에 얼마)
        </label>
        <input id="price" inputMode="numeric" value={price} onChange={(e) => setPrice(e.target.value)} />
        <label htmlFor="qty" className="label">
          수량 (몇 주)
        </label>
        <input id="qty" inputMode="numeric" value={qty} onChange={(e) => setQty(e.target.value)} />

        {error && (
          <p className="error" role="alert">
            {error}
          </p>
        )}
        <button type="submit" className="primary" disabled={busy}>
          {busy ? '저장하는 중…' : '저장하기'}
        </button>
        {!isNew && stock && (
          <button type="button" className="secondary" onClick={remove}>
            내 종목에서 지우기
          </button>
        )}
      </form>
    </section>
  )
}
