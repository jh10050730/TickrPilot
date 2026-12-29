import type { ReactNode } from 'react'
import { NavLink } from 'react-router-dom'

const icon = (path: ReactNode) => (
  <svg width="26" height="26" viewBox="0 0 24 24" fill="none" stroke="currentColor" strokeWidth="2" aria-hidden="true">
    {path}
  </svg>
)

const items = [
  { to: '/', label: '홈', icon: icon(<path d="M3 11l9-7 9 7v9a1 1 0 0 1-1 1h-5v-6h-6v6H4a1 1 0 0 1-1-1z" />) },
  {
    to: '/search',
    label: '검색',
    icon: icon(
      <>
        <circle cx="11" cy="11" r="7" />
        <path d="M20 20l-4-4" />
      </>,
    ),
  },
  {
    to: '/watchlist',
    label: '관심',
    icon: icon(<path d="M12 3l2.8 5.7 6.2.9-4.5 4.4 1 6.2L12 17.3 6.5 20.2l1-6.2L3 9.6l6.2-.9z" />),
  },
  {
    to: '/mock',
    label: '자산',
    icon: icon(
      <>
        <rect x="3" y="6" width="18" height="14" rx="2" />
        <path d="M16 13h2M3 10h18" />
      </>,
    ),
  },
]

export default function BottomNav() {
  return (
    <nav className="bottom-nav" aria-label="하단 메뉴">
      {items.map((item) => (
        <NavLink
          key={item.to}
          to={item.to}
          end={item.to === '/'}
          className={({ isActive }) => (isActive ? 'nav-item active' : 'nav-item')}
        >
          {item.icon}
          <span>{item.label}</span>
        </NavLink>
      ))}
    </nav>
  )
}
