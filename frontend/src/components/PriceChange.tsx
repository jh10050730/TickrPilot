import { ARROW, direction, won } from '../format'

/** "어제보다 ▲1,500원 (+0.84%)" — 상승 빨강, 하락 파랑, 색과 기호를 함께 */
export default function PriceChange({
  change,
  rate,
  label = '어제보다',
}: {
  change: number | null
  rate: number | null
  label?: string
}) {
  if (change === null || rate === null) {
    return <span className="muted">{label} 비교할 값이 없어요</span>
  }
  const dir = direction(change)
  const sign = change > 0 ? '+' : ''
  return (
    <span className={`change ${dir}`}>
      {label} {ARROW[dir]}
      {won(Math.abs(change))} ({sign}
      {rate.toFixed(2)}%)
    </span>
  )
}
