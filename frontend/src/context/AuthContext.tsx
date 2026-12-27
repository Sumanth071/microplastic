import React, { createContext, useCallback, useContext, useEffect, useState } from 'react'
import { api } from '../services/api'
import type { User } from '../types'

interface AuthContextValue {
  user: User | null
  loading: boolean
  login: (email: string, password: string) => Promise<void>
  register: (payload: { email: string; full_name: string; password: string; department?: string }) => Promise<void>
  logout: () => Promise<void>
  refreshUser: () => Promise<void>
  hasPermission: (code: string) => boolean
  hasRole: (...roles: string[]) => boolean
}

const AuthContext = createContext<AuthContextValue | null>(null)

export function AuthProvider({ children }: { children: React.ReactNode }) {
  const [user, setUser] = useState<User | null>(() => {
    const saved = localStorage.getItem('mp_user')
    return saved ? JSON.parse(saved) : null
  })
  const [loading, setLoading] = useState<boolean>(true)

  const refreshUser = useCallback(async () => {
    const token = localStorage.getItem('mp_access_token')
    if (!token) {
      setUser(null)
      setLoading(false)
      return
    }
    try {
      const res = await api.get<User>('/auth/me')
      setUser(res.data)
      localStorage.setItem('mp_user', JSON.stringify(res.data))
    } catch {
      localStorage.removeItem('mp_access_token')
      localStorage.removeItem('mp_refresh_token')
      localStorage.removeItem('mp_user')
      setUser(null)
    } finally {
      setLoading(false)
    }
  }, [])

  useEffect(() => {
    refreshUser()
  }, [refreshUser])

  const login = async (email: string, password: string) => {
    const res = await api.post('/auth/login', { email, password })
    localStorage.setItem('mp_access_token', res.data.access_token)
    localStorage.setItem('mp_refresh_token', res.data.refresh_token)
    localStorage.setItem('mp_user', JSON.stringify(res.data.user))
    setUser(res.data.user)
  }

  const register = async (payload: {
    email: string
    full_name: string
    password: string
    department?: string
  }) => {
    const res = await api.post('/auth/register', payload)
    localStorage.setItem('mp_access_token', res.data.access_token)
    localStorage.setItem('mp_refresh_token', res.data.refresh_token)
    localStorage.setItem('mp_user', JSON.stringify(res.data.user))
    setUser(res.data.user)
  }

  const logout = async () => {
    try {
      await api.post('/auth/logout')
    } catch {
      // ignore network errors during logout
    }
    localStorage.removeItem('mp_access_token')
    localStorage.removeItem('mp_refresh_token')
    localStorage.removeItem('mp_user')
    setUser(null)
  }

  const hasPermission = useCallback(
    (code: string) => Boolean(user?.permissions?.includes(code)),
    [user]
  )

  const hasRole = useCallback(
    (...roles: string[]) => Boolean(user && roles.includes(user.role)),
    [user]
  )

  return (
    <AuthContext.Provider value={{ user, loading, login, register, logout, refreshUser, hasPermission, hasRole }}>
      {children}
    </AuthContext.Provider>
  )
}

export function useAuth() {
  const ctx = useContext(AuthContext)
  if (!ctx) throw new Error('useAuth must be used inside AuthProvider')
  return ctx
}
