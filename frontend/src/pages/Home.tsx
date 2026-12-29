import { api } from '../api'

export default function Home({ onLogout }: { onLogout: () => void }) {
  async function logout() {
    await api('/logout', { method: 'POST' }).catch(() => {})
    onLogout()
  }

  return (
    <section>
      <h1>홈</h1>
      <p className="muted">내 종목 요약은 7단계에서 만들어요.</p>
      <button type="button" className="secondary" onClick={logout}>
        나가기 (로그아웃)
      </button>
    </section>
  )
}
