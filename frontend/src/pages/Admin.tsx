import { useCallback, useEffect, useState } from 'react'
import { Link } from 'react-router-dom'
import { api, ApiError } from '../api'

type User = { id: number; username: string; name: string; role: string; status: 'pending' | 'approved' | 'rejected'; created_at: string }

const STATUS_LABEL = { pending: '승인 기다림', approved: '사용 중', rejected: '거절됨' }

export default function Admin({ myId }: { myId: number }) {
  const [users, setUsers] = useState<User[] | null>(null)
  const [error, setError] = useState('')

  const load = useCallback(() => {
    api<{ items: User[] }>('/admin/users')
      .then((r) => setUsers(r.items))
      .catch((e) => setError(e instanceof ApiError ? e.message : '불러오지 못했어요'))
  }, [])

  useEffect(load, [load])

  async function change(user: User, action: 'approve' | 'reject') {
    const word = action === 'approve' ? '승인' : '거절'
    if (!window.confirm(`${user.name || user.username} 님을 ${word}할까요?`)) return
    try {
      await api(`/admin/users/${user.id}/${action}`, { method: 'POST' })
      load()
    } catch (e) {
      setError(e instanceof ApiError ? e.message : `${word}하지 못했어요`)
    }
  }

  return (
    <section>
      <Link to="/" className="back-link">
        ‹ 홈
      </Link>
      <h1>가입 승인</h1>
      {error && (
        <p className="error" role="alert">
          {error}
        </p>
      )}
      {users === null && !error && <p className="muted">불러오는 중이에요…</p>}
      {users && (
        <ul className="list panel">
          {users.map((u) => (
            <li key={u.id} className="list-row admin-row">
              <div>
                <div className="row-main">
                  {u.name || u.username} <span className="muted">({u.username})</span>
                </div>
                <div className="muted small-text">
                  {u.role === 'admin' ? '관리자' : STATUS_LABEL[u.status]} · {u.created_at.slice(0, 10)} 신청
                </div>
              </div>
              {u.id !== myId && (
                <div className="row-actions">
                  {u.status !== 'approved' && (
                    <button type="button" className="small primary-small" onClick={() => change(u, 'approve')}>
                      승인
                    </button>
                  )}
                  {u.status !== 'rejected' && (
                    <button type="button" className="small" onClick={() => change(u, 'reject')}>
                      {u.status === 'approved' ? '막기' : '거절'}
                    </button>
                  )}
                </div>
              )}
            </li>
          ))}
        </ul>
      )}
    </section>
  )
}
