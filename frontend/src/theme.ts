import { useSyncExternalStore } from 'react'

export type Theme = 'light' | 'dark'

const KEY = 'theme'
const media = window.matchMedia('(prefers-color-scheme: dark)')

/** 직접 고른 값이 있으면 그것, 없으면 기기 설정을 따른다 */
function resolve(): Theme {
  const saved = localStorage.getItem(KEY)
  if (saved === 'light' || saved === 'dark') return saved
  return media.matches ? 'dark' : 'light'
}

const listeners = new Set<() => void>()
let current: Theme = resolve()

function apply() {
  current = resolve()
  document.documentElement.dataset.theme = current
  document.querySelector('meta[name="theme-color"]')?.setAttribute('content', current === 'dark' ? '#0b0b0c' : '#ffffff')
  listeners.forEach((l) => l())
}

apply()
media.addEventListener('change', apply)

export function setTheme(t: Theme) {
  localStorage.setItem(KEY, t)
  apply()
}

export function useTheme(): Theme {
  return useSyncExternalStore(
    (cb) => {
      listeners.add(cb)
      return () => listeners.delete(cb)
    },
    () => current,
  )
}
