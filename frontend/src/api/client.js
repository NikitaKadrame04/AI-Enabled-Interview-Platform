import axios from 'axios'
// One configured axios instance used by every API call in the app.
const api = axios.create({
baseURL: import.meta.env.VITE_API_URL || 'http://127.0.0.1:8000',
timeout: 10000,
})


export default api