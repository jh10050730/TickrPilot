import { useState, type FormEvent } from 'react'
import { api, ApiError } from '../api'

export default function Login({ onSuccess }: { onSuccess: () => void }) {
  const [password, setPassword] = useState('')
  const [error, setError] = useState('')
  const [busy, setBusy] = useState(false)

  async function submit(e: FormEvent) {
    e.preventDefault()
    if (!password) {
      setError('비밀번호를 넣어 주세요')
      return
    }
    setBusy(true)
    setError('')
    try {
      await api('/login', { method: 'POST', body: JSON.stringify({ password }) })
      onSuccess()
    } catch (err) {
      setError(err instanceof ApiError ? err.message : '문제가 생겼어요')
      setPassword('')
    } finally {
      setBusy(false)
    }
  }

  return (
    <div className="login">
      <h1>주식 모아보기</h1>
      <p className="muted">가족 비밀번호를 넣어 주세요</p>
      <form onSubmit={submit}>
        <label htmlFor="pw" className="label">
          비밀번호
        </label>
        <input
          id="pw"
          type="password"
          autoComplete="current-password"
          value={password}
          onChange={(e) => setPassword(e.target.value)}
          autoFocus
        />
        {error && (
          <p className="error" role="alert">
            {error}
          </p>
        )}
        <button type="submit" className="primary" disabled={busy}>
          {busy ? '확인하는 중…' : '들어가기'}
        </button>
      </form>
    </div>
  )
}
