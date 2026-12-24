import axios from 'axios'
import { getToken } from '../lib/token'

// One configured axios instance used by every API call in the app.
const api = axios.create({
  baseURL: import.meta.env.VITE_API_URL || 'http://127.0.0.1:8000',
  timeout: 10000,
})

// AuthProvider registers a function here that logs the user out.
let onUnauthorized = null
export function setUnauthorizedHandler(handler) {
  onUnauthorized = handler
}

// Attach the login token to every request.
api.interceptors.request.use((config) => {
  const token = getToken()
  if (token) config.headers.Authorization = `Bearer ${token}`
  return config
})

// If the server says 401 to a request that carried a token, the token is expired or invalid.
api.interceptors.response.use(
  (response) => response,
  (error) => {
    const sentToken = Boolean(error.config?.headers?.Authorization)
    if (error.response?.status === 401 && sentToken && onUnauthorized) {
      onUnauthorized()
    }
    return Promise.reject(error)
  },
)

export default api