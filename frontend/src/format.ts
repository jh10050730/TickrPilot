// 화면에 보여줄 글자 만들기

const MARKETS: Record<string, string> = { KOSPI: '코스피', KOSDAQ: '코스닥', ETF: 'ETF' }

export function marketLabel(market: string): string {
  return MARKETS[market] ?? market
}

/** "2026-12-29" → "12/29" (올해가 아니면 "2025/12/29") */
export function formatDate(iso: string | null): string {
  if (!iso) return '날짜 모름'
  const [y, m, d] = iso.split('-')
  const short = `${Number(m)}/${Number(d)}`
  return Number(y) === new Date().getFullYear() ? short : `${y}/${short}`
}

export function won(n: number): string {
  return `${n.toLocaleString('ko-KR')}원`
}

/** 큰 금액을 "1,058조 7,610억원"처럼 줄인다 (억 아래는 버림) */
export function bigWon(n: number): string {
  const jo = Math.floor(n / 1e12)
  const eok = Math.floor((n % 1e12) / 1e8)
  if (jo > 0) return `${jo.toLocaleString('ko-KR')}조${eok ? ` ${eok.toLocaleString('ko-KR')}억` : ''}원`
  if (eok > 0) return `${eok.toLocaleString('ko-KR')}억원`
  return won(n)
}

/** 오르면 up, 내리면 down, 같으면 flat */
export function direction(n: number | null): 'up' | 'down' | 'flat' {
  if (n === null || n === 0) return 'flat'
  return n > 0 ? 'up' : 'down'
}

export const ARROW = { up: '▲', down: '▼', flat: '–' } as const

/** "▲ 1.34%" — 색과 기호를 함께 쓴다 */
export function rateText(rate: number | null): string {
  if (rate === null) return '–'
  const dir = direction(rate)
  return `${ARROW[dir]} ${Math.abs(rate).toFixed(2)}%`
}

/** "▲ 311,000원 (+20.73%)" */
export function pnlText(pnl: number | null, rate: number | null): string {
  if (pnl === null || rate === null) return '가격 모름'
  const dir = direction(pnl)
  return `${ARROW[dir]} ${won(Math.abs(pnl))} (${pnl > 0 ? '+' : ''}${rate.toFixed(2)}%)`
}
