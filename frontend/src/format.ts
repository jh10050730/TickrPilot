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
