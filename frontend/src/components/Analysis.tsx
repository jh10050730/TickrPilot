import { useEffect, useState } from 'react'
import { api } from '../api'
import { formatDate, won } from '../format'

type Result = {
  samples: number
  horizon_days: number
  up_chance: number
  down_chance: number
  range_low: number
  range_high: number
  range_low_rate: number
  range_high_rate: number
}
type Data = { result: Result | null; as_of: string | null; stale: boolean }

function signed(n: number): string {
  return `${n > 0 ? '+' : ''}${n.toFixed(1)}%`
}

/** 가격 흐름 분석 카드 (참고용, 통계 계산) */
export default function Analysis({ code }: { code: string }) {
  const [data, setData] = useState<Data | null>(null)
  const [failed, setFailed] = useState(false)

  useEffect(() => {
    api<Data>(`/stocks/${encodeURIComponent(code)}/analysis`)
      .then(setData)
      .catch(() => setFailed(true))
  }, [code])

  return (
    <div className="panel analysis">
      <div className="card-head">
        <h2>가격 흐름 분석</h2>
        <span className="tag">참고용</span>
      </div>
      {failed && <p className="muted">지금은 불러오지 못했어요</p>}
      {!data && !failed && <p className="muted">계산하는 중이에요…</p>}
      {data && !data.result && <p className="muted">가격 기록이 아직 모자라서 계산할 수 없어요</p>}
      {data?.result && (
        <>
          <div className="two-cells">
            <div className="chance up-bg">
              <div className="muted small-text">한 달 뒤 올랐던 비율</div>
              <div className="chance-number up">▲ {data.result.up_chance}%</div>
            </div>
            <div className="chance down-bg">
              <div className="muted small-text">한 달 뒤 내렸던 비율</div>
              <div className="chance-number down">▼ {data.result.down_chance}%</div>
            </div>
          </div>
          <p className="range">
            한 달 뒤 흔했던 범위: <b>{won(data.result.range_low)}</b> ~ <b>{won(data.result.range_high)}</b>
            <span className="muted small-text">
              {' '}
              ({signed(data.result.range_low_rate)} ~ {signed(data.result.range_high_rate)})
            </span>
          </p>
          <p className="muted small-text">
            지난 1년 동안 어느 날 샀다면 한 달({data.result.horizon_days}거래일) 뒤 어땠는지 {data.result.samples}번
            계산한 결과예요. {formatDate(data.as_of)} 가격까지 썼어요. 앞으로도 그렇다는 뜻은 아니에요.
          </p>
          {data.stale && <p className="notice">업데이트 실패: 마지막으로 받은 가격으로 계산했어요</p>}
        </>
      )}
    </div>
  )
}
