import React, { useEffect, useState } from 'react'
import { UserCircle, KeyRound, History } from 'lucide-react'
import { apiRequest } from '../api/client'
import { useAuth } from '../context/AuthContext'
import { useUI } from '../context/UIContext'
import { Badge } from '../components/Badge'

interface LoginAct {
  id: number
  email_attempted: string
  ip_address?: string
  success: boolean
  failure_reason?: string
  created_at: string
}

export function ProfilePage() {
  const { user, refreshUser } = useAuth()
  const { toast } = useUI()
  const [fullName, setFullName] = useState(user?.full_name || '')
  const [jobTitle, setJobTitle] = useState(user?.job_title || '')
  const [currentPassword, setCurrentPassword] = useState('')
  const [newPassword, setNewPassword] = useState('')
  const [activities, setActivities] = useState<LoginAct[]>([])

  useEffect(() => {
    apiRequest<LoginAct[]>('/auth/login-activities').then(setActivities).catch(() => {})
  }, [])

  const updateProfile = async (e: React.FormEvent) => {
    e.preventDefault()
    await apiRequest('/auth/me', {
      method: 'PATCH',
      body: JSON.stringify({ full_name: fullName, job_title: jobTitle }),
    })
    await refreshUser()
    toast('Profile updated', 'success')
  }

  const changePassword = async (e: React.FormEvent) => {
    e.preventDefault()
    try {
      await apiRequest('/auth/change-password', {
        method: 'POST',
        body: JSON.stringify({ current_password: currentPassword, new_password: newPassword }),
      })
      toast('Password changed', 'success')
      setCurrentPassword('')
      setNewPassword('')
    } catch (err: unknown) {
      toast(err instanceof Error ? err.message : 'Password change failed', 'error')
    }
  }

  return (
    <div className="space-y-6">
      <div>
        <h1 className="text-2xl font-bold tracking-tight">Profile & Security</h1>
        <p className="text-sm text-slate-500 dark:text-slate-400">
          Manage your profile, password credentials, and review recent login activity.
        </p>
      </div>

      <div className="grid grid-cols-1 lg:grid-cols-2 gap-6">
        <form onSubmit={updateProfile} className="card p-5 space-y-4">
          <h3 className="font-bold text-sm flex items-center gap-2">
            <UserCircle className="w-4 h-4 text-indigo-500" /> Profile Information
          </h3>
          <div>
            <label className="block text-xs font-medium mb-1">Full Name</label>
            <input className="input-field" value={fullName} onChange={(e) => setFullName(e.target.value)} required />
          </div>
          <div>
            <label className="block text-xs font-medium mb-1">Job Title</label>
            <input className="input-field" value={jobTitle} onChange={(e) => setJobTitle(e.target.value)} />
          </div>
          <div className="text-xs text-slate-400">
            Role: <Badge label={user?.role.display_name || ''} />
          </div>
          <button type="submit" className="btn-primary">
            Save Profile
          </button>
        </form>

        <form onSubmit={changePassword} className="card p-5 space-y-4">
          <h3 className="font-bold text-sm flex items-center gap-2">
            <KeyRound className="w-4 h-4 text-indigo-500" /> Change Password
          </h3>
          <div>
            <label className="block text-xs font-medium mb-1">Current Password</label>
            <input
              type="password"
              className="input-field"
              value={currentPassword}
              onChange={(e) => setCurrentPassword(e.target.value)}
              required
            />
          </div>
          <div>
            <label className="block text-xs font-medium mb-1">New Password (min 8 chars)</label>
            <input
              type="password"
              className="input-field"
              minLength={8}
              value={newPassword}
              onChange={(e) => setNewPassword(e.target.value)}
              required
            />
          </div>
          <button type="submit" className="btn-primary">
            Update Password
          </button>
        </form>
      </div>

      <div className="card p-5 space-y-3">
        <h3 className="font-bold text-sm flex items-center gap-2">
          <History className="w-4 h-4 text-indigo-500" /> Login Activity History
        </h3>
        <div className="divide-y divide-slate-100 dark:divide-slate-800 text-xs">
          {activities.map((a) => (
            <div key={a.id} className="py-2.5 flex items-center justify-between">
              <div>
                <span className="font-semibold">{a.email_attempted}</span> · IP {a.ip_address || 'local'}
                {a.failure_reason && <span className="text-rose-500 ml-2">({a.failure_reason})</span>}
              </div>
              <div className="flex items-center gap-3">
                <span className="text-slate-400">{new Date(a.created_at).toLocaleString()}</span>
                <Badge label={a.success ? 'passed' : 'failed'} />
              </div>
            </div>
          ))}
        </div>
      </div>
    </div>
  )
}
