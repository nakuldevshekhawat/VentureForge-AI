/**
 * AuthContext — IBM App ID OIDC integration
 * In APPID_BYPASS mode (dev), uses a mock user from localStorage.
 */
import React, { createContext, useContext, useEffect, useState } from 'react'
import type { User } from '@/types'

interface AuthContextValue {
  user: User | null
  loading: boolean
  login: (token: string, user: User) => void
  logout: () => void
  isAuthenticated: boolean
}

const AuthContext = createContext<AuthContextValue | null>(null)

const MOCK_USER: User = {
  user_id: 'dev-user-001',
  email: 'founder@ventureforge.ai',
  name: 'Demo Founder',
  plan: 'lite',
}

export function AuthProvider({ children }: { children: React.ReactNode }) {
  const [user, setUser] = useState<User | null>(null)
  const [loading, setLoading] = useState(true)

  useEffect(() => {
    // In dev mode, auto-login with mock user
    const isDev = import.meta.env.DEV || import.meta.env.VITE_APPID_BYPASS === 'true'
    if (isDev) {
      setUser(MOCK_USER)
      setLoading(false)
      return
    }
    // Production: restore from localStorage
    const stored = localStorage.getItem('vf_user')
    if (stored) {
      try { setUser(JSON.parse(stored)) } catch { /* ignore */ }
    }
    setLoading(false)
  }, [])

  const login = (token: string, user: User) => {
    localStorage.setItem('vf_token', token)
    localStorage.setItem('vf_user', JSON.stringify(user))
    setUser(user)
  }

  const logout = () => {
    localStorage.removeItem('vf_token')
    localStorage.removeItem('vf_user')
    setUser(null)
  }

  return (
    <AuthContext.Provider value={{ user, loading, login, logout, isAuthenticated: !!user }}>
      {children}
    </AuthContext.Provider>
  )
}

export function useAuth(): AuthContextValue {
  const ctx = useContext(AuthContext)
  if (!ctx) throw new Error('useAuth must be used within AuthProvider')
  return ctx
}
