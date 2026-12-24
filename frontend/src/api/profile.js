import api from './client'

export async function getProfile() {
  const { data } = await api.get('/profile/me')
  return data
}

export async function updateProfile(payload) {
  const { data } = await api.put('/profile/me', payload)
  return data
}