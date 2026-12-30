import ThemeToggle from '../components/ThemeToggle'
import { useState, type FormEvent, type ReactNode } from 'react'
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
  const [showPw, setShowPw] = useState(false)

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

  const signup = mode === 'signup'

  return (
    <div className="auth">
      <aside className="auth-hero">
        <span className="auth-brand">TickrPilot</span>
        <div className="auth-copy">
          <p className="auth-headline">
            우리 가족 주식,
            <br />
            한눈에 편하게.
          </p>
          <ol className="auth-points">
            <li>
              <span>01</span>한국거래소 종가 그대로, 날짜와 함께
            </li>
            <li>
              <span>02</span>연습용 돈으로 해 보는 모의 투자
            </li>
            <li>
              <span>03</span>관리자가 승인한 가족만 들어와요
            </li>
          </ol>
        </div>
        <svg className="auth-art" viewBox="0 0 600 160" preserveAspectRatio="none" aria-hidden="true">
          <polyline
            points="0,140 60,128 120,134 180,104 240,112 300,80 360,88 420,58 480,64 540,34 600,22"
            fill="none"
            stroke="currentColor"
            strokeWidth="1.5"
            vectorEffect="non-scaling-stroke"
          />
        </svg>
      </aside>

      <main className="auth-panel">
        <ThemeToggle className="auth-theme icon-only" />
        {mode === 'sent' ? (
          <div className="auth-box fade-in">
            <span className="auth-check" aria-hidden="true">
              ✓
            </span>
            <h1>가입 신청을 받았어요</h1>
            <Steps current={2} />
            <p className="muted">관리자가 승인하면 같은 아이디로 들어올 수 있어요.</p>
            <button type="button" className="primary" onClick={() => switchTo('login')}>
              로그인 화면으로
            </button>
          </div>
        ) : (
          <div className="auth-box">
            <div className={signup ? 'segment right' : 'segment'} role="tablist" aria-label="로그인 또는 회원가입">
              <span className="segment-thumb" aria-hidden="true" />
              <button type="button" role="tab" aria-selected={!signup} onClick={() => switchTo('login')}>
                로그인
              </button>
              <button type="button" role="tab" aria-selected={signup} onClick={() => switchTo('signup')}>
                회원가입
              </button>
            </div>

            <div key={mode} className="auth-heading fade-in">
              <h1>{signup ? '회원가입' : '어서 오세요'}</h1>
              {signup ? <Steps current={1} /> : <p className="muted">아이디와 비밀번호를 넣어 주세요.</p>}
            </div>

            <form onSubmit={submit} className="auth-form" noValidate>
              <Reveal open={signup}>
                <Field id="name" label="이름" hint="화면에 보이는 이름이에요. 한글도 돼요.">
                  <input id="name" autoComplete="name" value={name} onChange={(e) => setName(e.target.value)} aria-describedby="name-hint" />
                </Field>
              </Reveal>
              <Field id="id" label="아이디">
                <input
                  id="id"
                  autoComplete="username"
                  autoCapitalize="none"
                  spellCheck={false}
                  value={username}
                  onChange={(e) => setUsername(e.target.value)}
                  aria-describedby={signup ? 'id-hint' : undefined}
                />
              </Field>
              <Reveal open={signup}>
                <p id="id-hint" className="hint">
                  한글은 안 돼요. 띄어쓰기 없이 4글자 이상.
                </p>
              </Reveal>
              <Field id="pw" label="비밀번호">
                <div className="pw-wrap">
                  <input
                    id="pw"
                    type={showPw ? 'text' : 'password'}
                    autoComplete={signup ? 'new-password' : 'current-password'}
                    value={password}
                    onChange={(e) => setPassword(e.target.value)}
                    aria-describedby={signup ? 'pw-hint' : undefined}
                  />
                  <button type="button" className="pw-toggle" onClick={() => setShowPw(!showPw)} aria-pressed={showPw}>
                    {showPw ? '숨기기' : '보기'}
                  </button>
                </div>
              </Field>
              <Reveal open={signup}>
                <p id="pw-hint" className="hint">
                  한글은 안 돼요. 6글자 이상.
                </p>
                <Field id="pw2" label="비밀번호 한 번 더">
                  <input
                    id="pw2"
                    type={showPw ? 'text' : 'password'}
                    autoComplete="new-password"
                    value={password2}
                    onChange={(e) => setPassword2(e.target.value)}
                  />
                </Field>
              </Reveal>
              {error && (
                <p className="error" role="alert">
                  {error}
                </p>
              )}
              <button type="submit" className="primary" disabled={busy}>
                {busy ? '확인하는 중…' : signup ? '가입 신청' : '로그인'}
              </button>
            </form>
            <p className="auth-foot muted">
              {signup ? '이미 아이디가 있나요?' : '처음 오셨나요?'}{' '}
              <button type="button" className="inline-link" onClick={() => switchTo(signup ? 'login' : 'signup')}>
                {signup ? '로그인' : '회원가입'}
              </button>
            </p>
          </div>
        )}
      </main>
    </div>
  )
}

/** 열고 닫을 때 높이가 부드럽게 바뀌는 칸. 닫혀 있으면 누를 수도, 읽히지도 않는다. */
function Reveal({ open, children }: { open: boolean; children: ReactNode }) {
  return (
    <div className={open ? 'reveal open' : 'reveal'} inert={!open} aria-hidden={!open}>
      <div className="reveal-inner">{children}</div>
    </div>
  )
}

function Field({ id, label, hint, children }: { id: string; label: string; hint?: string; children: ReactNode }) {
  return (
    <div className="field">
      <label htmlFor={id} className="label">
        {label}
      </label>
      {children}
      {hint && (
        <p id={`${id}-hint`} className="hint">
          {hint}
        </p>
      )}
    </div>
  )
}

/** 가입 순서: ① 신청 → ② 관리자 승인 → ③ 사용 */
function Steps({ current }: { current: 1 | 2 }) {
  const steps = ['신청', '관리자 승인', '사용']
  return (
    <ol className="steps">
      {steps.map((s, i) => (
        <li
          key={s}
          className={i + 1 === current ? 'now' : i + 1 < current ? 'done' : ''}
          aria-current={i + 1 === current ? 'step' : undefined}
        >
          <span className="step-num">{i + 1 < current ? '✓' : i + 1}</span>
          {s}
        </li>
      ))}
    </ol>
  )
}
