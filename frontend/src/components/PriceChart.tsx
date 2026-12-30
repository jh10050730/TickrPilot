import {
  CandlestickSeries,
  ColorType,
  createChart,
  HistogramSeries,
  type IChartApi,
} from 'lightweight-charts'
import { useEffect, useRef } from 'react'
import { useTheme } from '../theme'

export type Candle = {
  date: string
  open: number
  high: number
  low: number
  close: number
  volume: number
}

const COLORS = {
  light: { bg: '#ffffff', text: '#333333', grid: '#f0f0f2', border: '#d9d9de', up: '#e0283c', down: '#1b64da', upVol: 'rgba(224,40,60,0.45)', downVol: 'rgba(27,100,218,0.45)' },
  dark: { bg: '#161618', text: '#c8c8ce', grid: '#232327', border: '#3a3a40', up: '#ff5a68', down: '#4c8dff', upVol: 'rgba(255,90,104,0.45)', downVol: 'rgba(76,141,255,0.45)' },
}

/** 캔들 그래프(위) + 거래된 주식 수(아래). TradingView 출처 로고는 켜 둔다. */
export default function PriceChart({ candles }: { candles: Candle[] }) {
  const box = useRef<HTMLDivElement>(null)
  const theme = useTheme()

  useEffect(() => {
    if (!box.current) return
    const k = COLORS[theme]
    const UP = k.up
    const DOWN = k.down
    const chart: IChartApi = createChart(box.current, {
      autoSize: true,
      layout: {
        background: { type: ColorType.Solid, color: k.bg },
        textColor: k.text,
        fontSize: 14,
        attributionLogo: true,
      },
      localization: {
        locale: 'ko-KR',
        priceFormatter: (p: number) => Math.round(p).toLocaleString('ko-KR'),
      },
      grid: { vertLines: { color: k.grid }, horzLines: { color: k.grid } },
      timeScale: { borderColor: k.border },
      rightPriceScale: { borderColor: k.border },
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
        color: c.close >= c.open ? k.upVol : k.downVol,
      })),
    )
    chart.panes()[0]?.setStretchFactor(3)
    chart.panes()[1]?.setStretchFactor(1)

    chart.timeScale().fitContent()
    return () => chart.remove()
  }, [candles, theme])

  return <div ref={box} className="chart" />
}
