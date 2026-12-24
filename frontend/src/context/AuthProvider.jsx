import { useEffect, useState } from 'react'
import { getMe, loginUser, registerUser } from '../api/auth'
import { setUnauthorizedHandler } from '../api/client'
import { clearToken, getToken, setToken } from '../lib/token'
import { AuthContext } from './AuthContext'

export default function AuthProvider({ children }) {
  const [user, setUser] = useState(null)
  // If a token exists we must ask the server who it belongs to before showing any page.
  const [loading, setLoading] = useState(() => Boolean(getToken()))

  // Restore the session after a page refresh.
  useEffect(() => {
    if (!getToken()) return
    let cancelled = false
    getMe()
      .then((me) => {
        if (!cancelled) setUser(me)
      })
      .catch(() => {
        // 401 is handled by the interceptor below. Other errors (offline) keep the token.
      })
      .finally(() => {
        if (!cancelled) setLoading(false)
      })
    return () => {
      cancelled = true
    }
  }, [])

  // Any 401 on a request that carried a token logs the user out everywhere.
  useEffect(() => {
    setUnauthorizedHandler(() => {
      clearToken()
      setUser(null)
    })
    return () => setUnauthorizedHandler(null)
  }, [])

  async function login(email, password) {
    const { access_token } = await loginUser({ email, password })
    setToken(access_token)
    setUser(await getMe())
  }

  async function register(values) {
    await registerUser(values)
    await login(values.email, values.password) // log in straight after registering
  }

  function logout() {
    clearToken()
    setUser(null)
  }

  function updateUser(changes) {
    setUser((current) => (current ? { ...current, ...changes } : current))
  }

  return (
    <AuthContext.Provider value={{ user, loading, login, register, logout, updateUser }}>
      {children}
    </AuthContext.Provider>
  )
}