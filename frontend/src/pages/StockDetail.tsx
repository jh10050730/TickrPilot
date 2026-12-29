import { useEffect, useState } from 'react'
import { Link, useParams } from 'react-router-dom'
import { api, ApiError } from '../api'
import Analysis from '../components/Analysis'
import PriceChange from '../components/PriceChange'
import PriceChart, { type Candle } from '../components/PriceChart'
import { StockAvatar } from '../components/StockRow'
import { formatDate, marketLabel, won } from '../format'

type Status = { as_of: string | null; stale: boolean; provisional: boolean }
type Detail = Status & {
  code: string
  name: string
  market: string
  price: number | null
  change: number | null
  change_rate: number | null
  in_watchlist: boolean
}
type Prices = Status & { candles: Candle[] }
type Period = '1m' | '3m' | '1y'

const PERIODS: { key: Period; label: string }[] = [
  { key: '1m', label: '1개월' },
  { key: '3m', label: '3개월' },
  { key: '1y', label: '1년' },
]

function StatusNotice({ status }: { status: Status }) {
  return (
    <>
      {status.stale && (
        <p className="notice" role="status">
          업데이트 실패 — {formatDate(status.as_of)} 기준 마지막 저장값이에요
        </p>
      )}
      {status.provisional && (
        <p className="muted">장이 아직 끝나지 않아 오늘 가격은 바뀔 수 있어요</p>
      )}
    </>
  )
}

/** 처음 보는 종목은 1년치를 받느라 오래 걸리므로, 3초가 지나면 이유를 알려준다 */
function Loading() {
  const [slow, setSlow] = useState(false)
  useEffect(() => {
    const timer = setTimeout(() => setSlow(true), 3000)
    return () => clearTimeout(timer)
  }, [])
  return (
    <section>
      <p className="muted" role="status">
        불러오는 중이에요…
      </p>
      {slow && (
        <p className="notice">
          처음 보는 종목은 한국거래소에서 1년치 가격을 받느라 30초쯤 걸릴 수 있어요. 다음부터는
          빨라요.
        </p>
      )}
    </section>
  )
}

export default function StockDetail() {
  const { code = '' } = useParams()
  const [detail, setDetail] = useState<Detail | null>(null)
  const [prices, setPrices] = useState<Prices | null>(null)
  const [period, setPeriod] = useState<Period>('3m')
  const [error, setError] = useState('')
  const [watchBusy, setWatchBusy] = useState(false)
  const [watchError, setWatchError] = useState('')

  async function toggleWatch() {
    if (!detail) return
    setWatchBusy(true)
    setWatchError('')
    try {
      if (detail.in_watchlist) {
        await api(`/watchlist/${encodeURIComponent(detail.code)}`, { method: 'DELETE' })
      } else {
        await api('/watchlist', { method: 'POST', body: JSON.stringify({ code: detail.code }) })
      }
      setDetail({ ...detail, in_watchlist: !detail.in_watchlist })
    } catch (e) {
      // 이미 있음(409)·이미 없음(404)이면 화면만 맞춘다
      if (e instanceof ApiError && (e.status === 409 || e.status === 404)) {
        setDetail({ ...detail, in_watchlist: e.status === 409 })
      } else {
        setWatchError(e instanceof ApiError ? e.message : '바꾸지 못했어요')
      }
    } finally {
      setWatchBusy(false)
    }
  }

  useEffect(() => {
    let cancelled = false
    api<Detail>(`/stocks/${encodeURIComponent(code)}`)
      .then((d) => !cancelled && setDetail(d))
      .catch((e) => !cancelled && setError(e instanceof ApiError ? e.message : '문제가 생겼어요'))
    return () => {
      cancelled = true
    }
  }, [code])

  useEffect(() => {
    let cancelled = false
    api<Prices>(`/stocks/${encodeURIComponent(code)}/prices?period=${period}`)
      .then((p) => !cancelled && setPrices(p))
      .catch(() => {}) // 오류는 위 상세 정보에서 이미 보여준다
    return () => {
      cancelled = true
    }
  }, [code, period])

  if (error) {
    return (
      <section>
        <p className="error" role="alert">
          {error}
        </p>
      </section>
    )
  }
  if (!detail) return <Loading />

  return (
    <div className="detail">
      <div className="detail-main">
        <section className="panel detail-top">
          <div className="detail-head">
            <StockAvatar code={detail.code} name={detail.name} size={52} />
            <div className="detail-title">
              <h1 className="stock-title">{detail.name}</h1>
              <p className="muted">
                {marketLabel(detail.market)} · {detail.code}
              </p>
            </div>
            <button
              type="button"
              className={detail.in_watchlist ? 'watch-toggle on' : 'watch-toggle'}
              aria-pressed={detail.in_watchlist}
              disabled={watchBusy}
              onClick={toggleWatch}
            >
              <span aria-hidden="true">{detail.in_watchlist ? '★' : '☆'}</span>
              {detail.in_watchlist ? '관심 종목' : '관심 추가'}
            </button>
          </div>
          {watchError && (
            <p className="error" role="alert">
              {watchError}
            </p>
          )}

          {detail.price === null ? (
            <p className="notice">아직 가격 정보를 받지 못했어요. 잠시 뒤 다시 열어 주세요</p>
          ) : (
            <div className="quote">
              <p className="big-price">{won(detail.price)}</p>
              <p>
                <PriceChange change={detail.change} rate={detail.change_rate} />
              </p>
              <p className="muted">{formatDate(detail.as_of)} 기준</p>
            </div>
          )}
          <StatusNotice status={detail} />
        </section>

        <section className="panel">
          <div className="tabs" role="group" aria-label="기간 선택">
            {PERIODS.map((p) => (
              <button
                key={p.key}
                type="button"
                className={period === p.key ? 'tab active' : 'tab'}
                aria-pressed={period === p.key}
                onClick={() => setPeriod(p.key)}
              >
                {p.label}
              </button>
            ))}
          </div>
          {prices && prices.candles.length > 0 ? (
            <>
              <PriceChart candles={prices.candles} />
              <p className="chart-caption">위: 하루 가격 (빨강 오른 날, 파랑 내린 날) · 아래: 거래된 주식 수</p>
            </>
          ) : (
            <p className="muted pad">{prices ? '그래프로 보여줄 가격이 없어요' : '그래프를 불러오는 중이에요…'}</p>
          )}
        </section>
      </div>

      <aside className="detail-side">
        <Link to={`/mock?code=${encodeURIComponent(detail.code)}`} className="panel mock-cta">
          <span>
            <strong>연습으로 사고팔기</strong>
            <span className="muted">모의 투자 · 실제 돈 아님</span>
          </span>
          <span className="chevron" aria-hidden="true">
            ›
          </span>
        </Link>
        <Analysis code={detail.code} />
      </aside>
    </div>
  )
}
