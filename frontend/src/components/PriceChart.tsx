import {
  CandlestickSeries,
  ColorType,
  createChart,
  HistogramSeries,
  type IChartApi,
} from 'lightweight-charts'
import { useEffect, useRef } from 'react'

export type Candle = {
  date: string
  open: number
  high: number
  low: number
  close: number
  volume: number
}

const UP = '#d60000'
const DOWN = '#0051c7'

/** 캔들 그래프(위) + 거래된 주식 수(아래). TradingView 출처 로고는 켜 둔다. */
export default function PriceChart({ candles }: { candles: Candle[] }) {
  const box = useRef<HTMLDivElement>(null)

  useEffect(() => {
    if (!box.current) return
    const chart: IChartApi = createChart(box.current, {
      autoSize: true,
      layout: {
        background: { type: ColorType.Solid, color: '#ffffff' },
        textColor: '#333333',
        fontSize: 14,
        attributionLogo: true,
      },
      localization: {
        locale: 'ko-KR',
        priceFormatter: (p: number) => Math.round(p).toLocaleString('ko-KR'),
      },
      grid: { vertLines: { color: '#f0f0f0' }, horzLines: { color: '#f0f0f0' } },
      timeScale: { borderColor: '#cccccc' },
      rightPriceScale: { borderColor: '#cccccc' },
      // 부모님이 실수로 그래프를 움직이지 않도록 끌기·확대를 끈다
      handleScroll: false,
      handleScale: false,
    })

    const price = chart.addSeries(CandlestickSeries, {
      upColor: UP,
      downColor: DOWN,
      borderUpColor: UP,
      borderDownColor: DOWN,
      wickUpColor: UP,
      wickDownColor: DOWN,
    })
    price.setData(
      candles.map((c) => ({ time: c.date, open: c.open, high: c.high, low: c.low, close: c.close })),
    )

    const volume = chart.addSeries(
      HistogramSeries,
      {
        priceFormat: { type: 'volume' },
        priceLineVisible: false,
        lastValueVisible: false,
      },
      1,
    )
    volume.setData(
      candles.map((c) => ({
        time: c.date,
        value: c.volume,
        color: c.close >= c.open ? 'rgba(214,0,0,0.5)' : 'rgba(0,81,199,0.5)',
      })),
    )
    chart.panes()[0]?.setStretchFactor(3)
    chart.panes()[1]?.setStretchFactor(1)

    chart.timeScale().fitContent()
    return () => chart.remove()
  }, [candles])

  return <div ref={box} className="chart" />
}
