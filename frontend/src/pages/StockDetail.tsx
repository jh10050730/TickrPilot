import { useParams } from 'react-router-dom'

export default function StockDetail() {
  const { code } = useParams()
  return (
    <section>
      <h1>종목 {code}</h1>
      <p className="muted">종목 상세(그래프)는 4단계에서 만들어요.</p>
    </section>
  )
}
