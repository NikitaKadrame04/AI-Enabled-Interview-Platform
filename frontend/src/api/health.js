import api from './client'
// Calls GET /health and returns the JSON body, e.g. { status: "ok" }.
export async function getHealth() {
const { data } = await api.get('/health')
return data
}