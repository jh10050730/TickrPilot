import { useState, type FormEvent } from 'react'
import { api, ApiError } from '../api'

type Mode = 'login' | 'signup' | 'sent'

export default function Login({ onSuccess }: { onSuccess: () => void }) {
  const [mode, setMode] = useState<Mode>('login')
  const [username, setUsername] = useState('')
  const [password, setPassword] = useState('')
  const [password2, setPassword2] = useState('')
  const [error, setError] = useState('')
  const [busy, setBusy] = useState(false)

  function switchTo(next: Mode) {
    setMode(next)
    setError('')
    setPassword('')
    setPassword2('')
  }

  async function submit(e: FormEvent) {
    e.preventDefault()
    if (!username.trim() || !password) {
      setError('아이디와 비밀번호를 넣어 주세요')
      return
    }
    if (mode === 'signup' && password !== password2) {
      setError('두 번 넣은 비밀번호가 달라요')
      return
    }
    setBusy(true)
    setError('')
    try {
      const body = JSON.stringify({ username: username.trim(), password })
      if (mode === 'signup') {
        await api('/signup', { method: 'POST', body })
        switchTo('sent')
      } else {
        await api('/login', { method: 'POST', body })
        onSuccess()
      }
    } catch (err) {
      setError(err instanceof ApiError ? err.message : '문제가 생겼어요')
      setPassword('')
      setPassword2('')
    } finally {
      setBusy(false)
    }
  }

  if (mode === 'sent') {
    return (
      <div className="login">
        <h1 className="brand">TickrPilot</h1>
        <div className="card">
          <h2>가입 신청을 받았어요</h2>
          <p className="muted">관리자가 승인하면 들어올 수 있어요. 승인되면 같은 아이디로 로그인해 주세요.</p>
        </div>
        <button type="button" className="primary" onClick={() => switchTo('login')}>
          로그인 화면으로
        </button>
      </div>
    )
  }

  const signup = mode === 'signup'
  return (
    <div className="login">
      <h1 className="brand">TickrPilot</h1>
      <p className="muted">{signup ? '가입 신청 후 관리자가 승인하면 쓸 수 있어요' : '가족 주식 보기 · 모의 투자'}</p>
      <form onSubmit={submit} className="card form">
        <label htmlFor="id" className="label">
          아이디
        </label>
        <input id="id" autoComplete="username" value={username} onChange={(e) => setUsername(e.target.value)} autoFocus />
        <label htmlFor="pw" className="label">
          비밀번호{signup && ' (6글자 이상)'}
        </label>
        <input
          id="pw"
          type="password"
          autoComplete={signup ? 'new-password' : 'current-password'}
          value={password}
          onChange={(e) => setPassword(e.target.value)}
        />
        {signup && (
          <>
            <label htmlFor="pw2" className="label">
              비밀번호 한 번 더
            </label>
            <input
              id="pw2"
              type="password"
              autoComplete="new-password"
              value={password2}
              onChange={(e) => setPassword2(e.target.value)}
            />
          </>
        )}
        {error && (
          <p className="error" role="alert">
            {error}
          </p>
        )}
        <button type="submit" className="primary" disabled={busy}>
          {busy ? '확인하는 중…' : signup ? '가입 신청하기' : '들어가기'}
        </button>
      </form>
      <button type="button" className="link-button" onClick={() => switchTo(signup ? 'login' : 'signup')}>
        {signup ? '이미 아이디가 있어요 · 로그인' : '처음이에요 · 가입 신청'}
      </button>
    </div>
  )
}
