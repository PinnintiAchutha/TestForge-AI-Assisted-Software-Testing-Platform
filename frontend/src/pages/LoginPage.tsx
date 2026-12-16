import React, { useState } from 'react'
import { useNavigate } from 'react-router-dom'
import { FlaskConical, Lock, Mail, User, KeyRound, Shield } from 'lucide-react'
import { useAuth } from '../context/AuthContext'
import { useUI } from '../context/UIContext'
import { apiRequest } from '../api/client'

export function LoginPage() {
  const { login, register } = useAuth()
  const { toast } = useUI()
  const navigate = useNavigate()

  const [mode, setMode] = useState<'login' | 'register' | 'reset'>('login')
  const [identifier, setIdentifier] = useState('admin@testforge.io')
  const [password, setPassword] = useState('Admin@1234')
  const [email, setEmail] = useState('')
  const [username, setUsername] = useState('')
  const [fullName, setFullName] = useState('')
  const [roleName, setRoleName] = useState('qa_engineer')
  const [resetToken, setResetToken] = useState('')
  const [newPassword, setNewPassword] = useState('')
  const [resetRequested, setResetRequested] = useState(false)
  const [busy, setBusy] = useState(false)

  const handleSubmit = async (e: React.FormEvent) => {
    e.preventDefault()
    setBusy(true)
    try {
      if (mode === 'login') {
        await login(identifier, password)
        toast('Welcome back to TestForge', 'success')
        navigate('/dashboard')
      } else if (mode === 'register') {
        await register({ email, username, full_name: fullName, password, role_name: roleName })
        toast('Account created successfully', 'success')
        navigate('/dashboard')
      } else if (!resetRequested) {
        const res = await apiRequest<{ message: string; reset_token_preview?: string }>(
          '/auth/password-reset/request',
          { method: 'POST', body: JSON.stringify({ email }) }
        )
        setResetRequested(true)
        if (res.reset_token_preview) setResetToken(res.reset_token_preview)
        toast(res.message, 'info')
      } else {
        await apiRequest('/auth/password-reset/confirm', {
          method: 'POST',
          body: JSON.stringify({ token: resetToken, new_password: newPassword }),
        })
        toast('Password reset complete. Sign in with your new password.', 'success')
        setMode('login')
        setResetRequested(false)
      }
    } catch (err: unknown) {
      toast(err instanceof Error ? err.message : 'Authentication failed', 'error')
    } finally {
      setBusy(false)
    }
  }

  const quickFill = (em: string, pw: string) => {
    setMode('login')
    setIdentifier(em)
    setPassword(pw)
  }

  return (
    <div className="min-h-screen flex items-center justify-center p-4 bg-gradient-to-br from-slate-950 via-indigo-950/60 to-slate-950 text-slate-100">
      <div className="w-full max-w-md bg-slate-900/90 backdrop-blur border border-slate-800 rounded-2xl shadow-2xl p-7">
        <div className="flex items-center gap-3 mb-6">
          <div className="w-11 h-11 rounded-xl bg-gradient-to-br from-indigo-500 to-violet-600 flex items-center justify-center text-white shadow-lg">
            <FlaskConical className="w-6 h-6" />
          </div>
          <div>
            <h1 className="text-xl font-bold tracking-tight">TestForge Enterprise</h1>
            <p className="text-xs text-slate-400">AI-Assisted Software Testing Platform</p>
          </div>
        </div>

        <div className="flex gap-1 p-1 rounded-xl bg-slate-950 border border-slate-800 mb-6 text-xs font-medium">
          {(['login', 'register', 'reset'] as const).map((tab) => (
            <button
              key={tab}
              type="button"
              onClick={() => setMode(tab)}
              className={`flex-1 py-2 rounded-lg capitalize transition-colors ${
                mode === tab ? 'bg-indigo-600 text-white' : 'text-slate-400 hover:text-slate-200'
              }`}
            >
              {tab === 'reset' ? 'Reset Password' : tab}
            </button>
          ))}
        </div>

        <form onSubmit={handleSubmit} className="space-y-4">
          {mode === 'login' && (
            <>
              <div>
                <label className="block text-xs font-medium text-slate-300 mb-1.5">Email or Username</label>
                <div className="relative">
                  <Mail className="w-4 h-4 text-slate-500 absolute left-3 top-2.5" />
                  <input
                    className="input-field pl-9"
                    value={identifier}
                    onChange={(e) => setIdentifier(e.target.value)}
                    required
                  />
                </div>
              </div>
              <div>
                <label className="block text-xs font-medium text-slate-300 mb-1.5">Password</label>
                <div className="relative">
                  <Lock className="w-4 h-4 text-slate-500 absolute left-3 top-2.5" />
                  <input
                    type="password"
                    className="input-field pl-9"
                    value={password}
                    onChange={(e) => setPassword(e.target.value)}
                    required
                  />
                </div>
              </div>
            </>
          )}

          {mode === 'register' && (
            <>
              <div>
                <label className="block text-xs font-medium text-slate-300 mb-1.5">Full Name</label>
                <div className="relative">
                  <User className="w-4 h-4 text-slate-500 absolute left-3 top-2.5" />
                  <input
                    className="input-field pl-9"
                    value={fullName}
                    onChange={(e) => setFullName(e.target.value)}
                    required
                  />
                </div>
              </div>
              <div className="grid grid-cols-2 gap-3">
                <div>
                  <label className="block text-xs font-medium text-slate-300 mb-1.5">Username</label>
                  <input
                    className="input-field"
                    value={username}
                    onChange={(e) => setUsername(e.target.value)}
                    required
                  />
                </div>
                <div>
                  <label className="block text-xs font-medium text-slate-300 mb-1.5">Role</label>
                  <select
                    className="input-field"
                    value={roleName}
                    onChange={(e) => setRoleName(e.target.value)}
                  >
                    <option value="qa_engineer">QA Engineer</option>
                    <option value="developer">Developer</option>
                    <option value="project_manager">Project Manager</option>
                  </select>
                </div>
              </div>
              <div>
                <label className="block text-xs font-medium text-slate-300 mb-1.5">Email</label>
                <input
                  type="email"
                  className="input-field"
                  value={email}
                  onChange={(e) => setEmail(e.target.value)}
                  required
                />
              </div>
              <div>
                <label className="block text-xs font-medium text-slate-300 mb-1.5">Password (min 8 chars)</label>
                <input
                  type="password"
                  className="input-field"
                  value={password}
                  onChange={(e) => setPassword(e.target.value)}
                  minLength={8}
                  required
                />
              </div>
            </>
          )}

          {mode === 'reset' && (
            <>
              <div>
                <label className="block text-xs font-medium text-slate-300 mb-1.5">Account Email</label>
                <input
                  type="email"
                  className="input-field"
                  value={email}
                  onChange={(e) => setEmail(e.target.value)}
                  required
                />
              </div>
              {resetRequested && (
                <>
                  <div>
                    <label className="block text-xs font-medium text-slate-300 mb-1.5">Reset Token</label>
                    <input
                      className="input-field"
                      value={resetToken}
                      onChange={(e) => setResetToken(e.target.value)}
                      required
                    />
                  </div>
                  <div>
                    <label className="block text-xs font-medium text-slate-300 mb-1.5">New Password</label>
                    <input
                      type="password"
                      className="input-field"
                      value={newPassword}
                      onChange={(e) => setNewPassword(e.target.value)}
                      minLength={8}
                      required
                    />
                  </div>
                </>
              )}
            </>
          )}

          <button type="submit" disabled={busy} className="btn-primary w-full py-2.5">
            <KeyRound className="w-4 h-4" />
            {busy
              ? 'Processing...'
              : mode === 'login'
              ? 'Sign In to TestForge'
              : mode === 'register'
              ? 'Create Account'
              : resetRequested
              ? 'Confirm Password Reset'
              : 'Request Reset Token'}
          </button>
        </form>

        {mode === 'login' && (
          <div className="mt-6 pt-5 border-t border-slate-800">
            <div className="flex items-center gap-1.5 text-xs text-slate-400 mb-2.5">
              <Shield className="w-3.5 h-3.5 text-indigo-400" />
              Quick Demo Role Sign-In (Seeded Accounts)
            </div>
            <div className="grid grid-cols-2 gap-2 text-xs">
              <button
                type="button"
                onClick={() => quickFill('admin@testforge.io', 'Admin@1234')}
                className="px-2.5 py-1.5 rounded-lg bg-slate-800 hover:bg-slate-700 text-left"
              >
                <div className="font-semibold text-indigo-300">Admin</div>
                <div className="text-[11px] text-slate-400 truncate">admin@testforge.io</div>
              </button>
              <button
                type="button"
                onClick={() => quickFill('qa@testforge.io', 'QaLead@1234')}
                className="px-2.5 py-1.5 rounded-lg bg-slate-800 hover:bg-slate-700 text-left"
              >
                <div className="font-semibold text-emerald-300">QA Engineer</div>
                <div className="text-[11px] text-slate-400 truncate">qa@testforge.io</div>
              </button>
              <button
                type="button"
                onClick={() => quickFill('dev@testforge.io', 'DevAlex@1234')}
                className="px-2.5 py-1.5 rounded-lg bg-slate-800 hover:bg-slate-700 text-left"
              >
                <div className="font-semibold text-sky-300">Developer</div>
                <div className="text-[11px] text-slate-400 truncate">dev@testforge.io</div>
              </button>
              <button
                type="button"
                onClick={() => quickFill('pm@testforge.io', 'PmPriya@1234')}
                className="px-2.5 py-1.5 rounded-lg bg-slate-800 hover:bg-slate-700 text-left"
              >
                <div className="font-semibold text-amber-300">Project Manager</div>
                <div className="text-[11px] text-slate-400 truncate">pm@testforge.io</div>
              </button>
            </div>
          </div>
        )}
      </div>
    </div>
  )
}
