import api from './client'

export async function registerUser({ fullName, email, password }) {
  const { data } = await api.post('/auth/register', {
    full_name: fullName,
    email,
    password,
  })
  return data
}

export async function loginUser({ email, password }) {
  const { data } = await api.post('/auth/login', { email, password })
  return data // { access_token, token_type }
}

export async function getMe() {
  const { data } = await api.get('/auth/me')
  return data
}