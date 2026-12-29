import { useEffect, useState } from 'react'
import { Navigate, Route, Routes } from 'react-router-dom'
import { api, setUnauthorizedHandler } from './api'
import BottomNav from './components/BottomNav'
import Home from './pages/Home'
import Login from './pages/Login'
import Search from './pages/Search'
import StockDetail from './pages/StockDetail'
import Watchlist from './pages/Watchlist'

type AuthState = 'checking' | 'in' | 'out'

export default function App() {
  const [auth, setAuth] = useState<AuthState>('checking')

  useEffect(() => {
    setUnauthorizedHandler(() => setAuth('out'))
    api('/me')
      .then(() => setAuth('in'))
      .catch(() => setAuth('out'))
  }, [])

  if (auth === 'checking') {
    return <p className="center-message">불러오는 중이에요…</p>
  }

  if (auth === 'out') {
    return <Login onSuccess={() => setAuth('in')} />
  }

  return (
    <div className="app">
      <main className="content">
        <Routes>
          <Route path="/" element={<Home onLogout={() => setAuth('out')} />} />
          <Route path="/search" element={<Search />} />
          <Route path="/watchlist" element={<Watchlist />} />
          <Route path="/stock/:code" element={<StockDetail />} />
          <Route path="*" element={<Navigate to="/" replace />} />
        </Routes>
      </main>
      <BottomNav />
    </div>
  )
}
