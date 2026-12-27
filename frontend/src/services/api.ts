import axios from 'axios'

export const api = axios.create({
  baseURL: '/api',
  timeout: 60000,
})

api.interceptors.request.use((config) => {
  const token = localStorage.getItem('mp_access_token')
  if (token) {
    config.headers.Authorization = `Bearer ${token}`
  }
  return config
})

let isRefreshing = false
let queue: Array<(token: string | null) => void> = []

api.interceptors.response.use(
  (res) => res,
  async (err) => {
    const original = err.config
    if (err.response?.status === 401 && !original?._retry && !original?.url?.includes('/auth/login')) {
      const refreshToken = localStorage.getItem('mp_refresh_token')
      if (!refreshToken) {
        localStorage.removeItem('mp_access_token')
        return Promise.reject(err)
      }
      if (isRefreshing) {
        return new Promise((resolve, reject) => {
          queue.push((token) => {
            if (!token) return reject(err)
            original.headers.Authorization = `Bearer ${token}`
            resolve(api(original))
          })
        })
      }
      original._retry = true
      isRefreshing = true
      try {
        const res = await axios.post('/api/auth/refresh', { refresh_token: refreshToken })
        const newAccess = res.data.access_token
        localStorage.setItem('mp_access_token', newAccess)
        localStorage.setItem('mp_refresh_token', res.data.refresh_token)
        queue.forEach((cb) => cb(newAccess))
        queue = []
        original.headers.Authorization = `Bearer ${newAccess}`
        return api(original)
      } catch (refreshErr) {
        localStorage.removeItem('mp_access_token')
        localStorage.removeItem('mp_refresh_token')
        localStorage.removeItem('mp_user')
        queue.forEach((cb) => cb(null))
        queue = []
        window.location.href = '/login'
        return Promise.reject(refreshErr)
      } finally {
        isRefreshing = false
      }
    }
    return Promise.reject(err)
  }
)

export function getErrorMessage(err: unknown): string {
  if (axios.isAxiosError(err)) {
    const detail = err.response?.data?.detail
    if (typeof detail === 'string') return detail
    if (Array.isArray(detail)) return detail.map((d) => d.msg || String(d)).join('; ')
    return err.message || 'Request failed'
  }
  return err instanceof Error ? err.message : 'Unexpected error'
}
