import { Link } from 'react-router-dom'
import { api } from '../api'
import type { Me } from '../App'

export default function Home({ me, onLogout }: { me: Me; onLogout: () => void }) {
  async function logout() {
    await api('/logout', { method: 'POST' }).catch(() => {})
    onLogout()
  }

  return (
    <section>
      <header className="page-head">
        <span className="brand">TickrPilot</span>
        <button type="button" className="link-button" onClick={logout}>
          나가기
        </button>
      </header>
      <p className="muted">{me.username} 님, 안녕하세요</p>
      {me.role === 'admin' && (
        <Link to="/admin" className="card link-card">
          가입 승인 관리 ›
        </Link>
      )}
      <p className="muted">내 종목 요약은 다음 단계에서 만들어요.</p>
    </section>
  )
}
