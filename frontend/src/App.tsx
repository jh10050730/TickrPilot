import { useEffect, useState } from 'react'
import { Navigate, Route, Routes } from 'react-router-dom'
import { api, setUnauthorizedHandler } from './api'
import ThemeToggle from './components/ThemeToggle'
import BottomNav from './components/BottomNav'
import TopSearch from './components/TopSearch'
import Admin from './pages/Admin'
import HoldingForm from './pages/HoldingForm'
import Home from './pages/Home'
import Login from './pages/Login'
import Mock from './pages/Mock'
import Search from './pages/Search'
import StockDetail from './pages/StockDetail'
import Watchlist from './pages/Watchlist'

export type Me = { id: number; username: string; name: string; role: 'admin' | 'user' }

function loadMe(set: (me: Me | null) => void) {
  api<Me>('/me')
    .then(set)
    .catch(() => set(null))
}

export default function App() {
  const [me, setMe] = useState<Me | null | undefined>(undefined)

  useEffect(() => {
    setUnauthorizedHandler(() => setMe(null))
    loadMe(setMe)
  }, [])

  if (me === undefined) {
    return <p className="center-message">불러오는 중이에요…</p>
  }

  if (me === null) {
    return <Login onSuccess={() => loadMe(setMe)} />
  }

  async function logout() {
    await api('/logout', { method: 'POST' }).catch(() => {})
    setMe(null)
  }

  return (
    <div className="shell">
      <BottomNav
        extra={
          <div className="nav-user">
            <span>{me.name} 님</span>
            <ThemeToggle />
            <button type="button" className="link-button" onClick={logout}>
              나가기
            </button>
          </div>
        }
      />
      <div className="main">
        <TopSearch />
        <main className="content">
          <Routes>
            <Route path="/" element={<Home me={me} onLogout={logout} />} />
            <Route path="/holdings/:id" element={<HoldingForm />} />
            <Route path="/mock" element={<Mock />} />
            <Route path="/search" element={<Search />} />
            <Route path="/watchlist" element={<Watchlist />} />
            <Route path="/stock/:code" element={<StockDetail />} />
            {me.role === 'admin' && <Route path="/admin" element={<Admin myId={me.id} />} />}
            <Route path="*" element={<Navigate to="/" replace />} />
          </Routes>
        </main>
      </div>
    </div>
  )
}
