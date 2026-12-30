import type { ReactNode } from 'react'
import { Link } from 'react-router-dom'
import { direction, rateText, won } from '../format'

// 흑백 디자인: 회색 단계만 쓴다
const AVATAR_COLORS = ['#f1f1f3', '#ececef', '#f4f4f6', '#e8e8eb', '#efeff2', '#eaeaed']
const AVATAR_TEXT = ['#111111', '#111111', '#111111', '#111111', '#111111', '#111111']

/** 종목 로고 대신 이름 첫 글자를 둥근 칸에 보여 준다 */
export function StockAvatar({ code, name, size = 44 }: { code: string; name: string; size?: number }) {
  const n = [...code].reduce((a, c) => a + c.charCodeAt(0), 0) % AVATAR_COLORS.length
  return (
    <span
      className="avatar"
      aria-hidden="true"
      style={{ width: size, height: size, background: AVATAR_COLORS[n], color: AVATAR_TEXT[n], fontSize: size * 0.42 }}
    >
      {name.replace(/^(KODEX|TIGER|KBSTAR|ACE|SOL|RISE|HANARO|ARIRANG|PLUS)\s*/, '').slice(0, 1)}
    </span>
  )
}

type Props = {
  code: string
  name: string
  sub?: ReactNode
  price?: number | null
  rate?: number | null
  rank?: number
  right?: ReactNode
  to?: string
}

/** 종목 한 줄: [순위] 로고 · 이름/설명 · 가격/등락률 */
export default function StockRow({ code, name, sub, price, rate, rank, right, to }: Props) {
  const dir = direction(rate ?? null)
  return (
    <Link to={to ?? `/stock/${encodeURIComponent(code)}`} className="stock-row">
      {rank !== undefined && <span className="rank">{rank}</span>}
      <StockAvatar code={code} name={name} />
      <span className="stock-row-main">
        <span className="stock-name">{name}</span>
        {sub && <span className="stock-sub">{sub}</span>}
      </span>
      {right ?? (
        <span className="stock-row-right">
          <span className="stock-price">{price === null || price === undefined ? '–' : won(price)}</span>
          {rate !== undefined && <span className={`stock-rate ${dir}`}>{rateText(rate)}</span>}
        </span>
      )}
    </Link>
  )
}
