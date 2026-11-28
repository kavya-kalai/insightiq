import React, { createContext, useContext, useState, useEffect } from 'react'
import type { UserProfile } from '../api'

interface AuthContextType {
  user: UserProfile | null
  token: string | null
  login: (token: string, user: UserProfile) => void
  logout: () => void
  isAuthenticated: boolean
}

const AuthContext = createContext<AuthContextType | null>(null)

export function AuthProvider({ children }: { children: React.ReactNode }) {
  const [token, setToken] = useState<string | null>(
    () => localStorage.getItem('insightiq_token')
  )
  const [user, setUser] = useState<UserProfile | null>(() => {
    try {
      const stored = localStorage.getItem('insightiq_user')
      return stored ? JSON.parse(stored) : null
    } catch {
      return null
    }
  })

  const login = (newToken: string, newUser: UserProfile) => {
    localStorage.setItem('insightiq_token', newToken)
    localStorage.setItem('insightiq_user', JSON.stringify(newUser))
    setToken(newToken)
    setUser(newUser)
  }

  const logout = () => {
    localStorage.removeItem('insightiq_token')
    localStorage.removeItem('insightiq_user')
    setToken(null)
    setUser(null)
  }

  return (
    <AuthContext.Provider value={{ user, token, login, logout, isAuthenticated: !!token }}>
      {children}
    </AuthContext.Provider>
  )
}

export function useAuth() {
  const ctx = useContext(AuthContext)
  if (!ctx) throw new Error('useAuth must be used within AuthProvider')
  return ctx
}
