import { useState, type FormEvent } from 'react'
import { api, ApiError } from '../api'

type Mode = 'login' | 'signup' | 'sent'

// 아이디·비밀번호에는 한글을 넣을 수 없다
const HANGUL = /[\u1100-\u11ff\u3130-\u318f\ua960-\ua97f\uac00-\ud7af\ud7b0-\ud7ff]/

export default function Login({ onSuccess }: { onSuccess: () => void }) {
  const [mode, setMode] = useState<Mode>('login')
  const [name, setName] = useState('')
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
    if (mode === 'signup') {
      if (!name.trim()) return setError('이름을 넣어 주세요')
      if (HANGUL.test(username)) return setError('아이디에는 한글을 넣을 수 없어요')
      if (HANGUL.test(password)) return setError('비밀번호에는 한글을 넣을 수 없어요')
      if (password !== password2) return setError('두 번 넣은 비밀번호가 달라요')
    }
    setBusy(true)
    setError('')
    try {
      const body = JSON.stringify({ username: username.trim(), password, name: name.trim() })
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
        {signup && (
          <>
            <label htmlFor="name" className="label">
              이름 (화면에 보여요)
            </label>
            <input id="name" autoComplete="name" value={name} onChange={(e) => setName(e.target.value)} />
          </>
        )}
        <label htmlFor="id" className="label">
          아이디{signup && ' (한글 안 됨, 4글자 이상)'}
        </label>
        <input
          id="id"
          autoComplete="username"
          autoCapitalize="none"
          spellCheck={false}
          value={username}
          onChange={(e) => setUsername(e.target.value)}
        />
        <label htmlFor="pw" className="label">
          비밀번호{signup && ' (한글 안 됨, 6글자 이상)'}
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
