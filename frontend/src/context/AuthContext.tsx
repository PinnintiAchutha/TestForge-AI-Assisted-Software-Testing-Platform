import React, { createContext, useContext, useEffect, useState } from 'react'
import { apiRequest, clearStoredTokens, getStoredToken, setStoredTokens } from '../api/client'
import type { User } from '../types'

interface AuthContextValue {
  user: User | null
  loading: boolean
  login: (identifier: string, password: string) => Promise<void>
  register: (data: {
    email: string
    username: string
    full_name: string
    password: string
    role_name: string
  }) => Promise<void>
  logout: () => void
  refreshUser: () => Promise<void>
}

const AuthContext = createContext<AuthContextValue | null>(null)

export function AuthProvider({ children }: { children: React.ReactNode }) {
  const [user, setUser] = useState<User | null>(null)
  const [loading, setLoading] = useState(true)

  const refreshUser = async () => {
    const token = getStoredToken()
    if (!token) {
      setUser(null)
      setLoading(false)
      return
    }
    try {
      const me = await apiRequest<User>('/auth/me')
      setUser(me)
    } catch {
      clearStoredTokens()
      setUser(null)
    } finally {
      setLoading(false)
    }
  }

  useEffect(() => {
    refreshUser()
  }, [])

  const login = async (email_or_username: string, password: string) => {
    const data = await apiRequest<{
      access_token: string
      refresh_token: string
      user: User
    }>('/auth/login', {
      method: 'POST',
      body: JSON.stringify({ email_or_username, password }),
    })
    setStoredTokens(data.access_token, data.refresh_token)
    setUser(data.user)
  }

  const register = async (payload: {
    email: string
    username: string
    full_name: string
    password: string
    role_name: string
  }) => {
    await apiRequest('/auth/register', {
      method: 'POST',
      body: JSON.stringify(payload),
    })
    await login(payload.email, payload.password)
  }

  const logout = () => {
    clearStoredTokens()
    setUser(null)
  }

  return (
    <AuthContext.Provider value={{ user, loading, login, register, logout, refreshUser }}>
      {children}
    </AuthContext.Provider>
  )
}

export function useAuth() {
  const ctx = useContext(AuthContext)
  if (!ctx) throw new Error('useAuth must be used inside AuthProvider')
  return ctx
}
