import { useState, useCallback } from 'react'
import axios from 'axios'

const TOKEN_KEY = 'plaintegia_token'
const USER_KEY = 'plaintegia_user'

export interface AuthUser {
  username: string
  role: string
  token: string
}

export function useAuth() {
  const [user, setUser] = useState<AuthUser | null>(() => {
    try {
      const raw = localStorage.getItem(USER_KEY)
      return raw ? JSON.parse(raw) : null
    } catch {
      return null
    }
  })

  const login = useCallback(async (username: string, password: string) => {
    const form = new URLSearchParams()
    form.append('username', username)
    form.append('password', password)
    const { data } = await axios.post('/api/auth/login', form, {
      headers: { 'Content-Type': 'application/x-www-form-urlencoded' },
    })
    const authUser: AuthUser = { username: data.username, role: data.role, token: data.access_token }
    localStorage.setItem(TOKEN_KEY, data.access_token)
    localStorage.setItem(USER_KEY, JSON.stringify(authUser))
    setUser(authUser)
    return authUser
  }, [])

  const logout = useCallback(() => {
    localStorage.removeItem(TOKEN_KEY)
    localStorage.removeItem(USER_KEY)
    setUser(null)
  }, [])

  return { user, login, logout, isOfficier: user?.role === 'officier' || user?.role === 'admin' }
}

export function getToken(): string | null {
  return localStorage.getItem(TOKEN_KEY)
}
