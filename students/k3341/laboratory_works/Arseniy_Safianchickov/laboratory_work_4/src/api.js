import axios from 'axios'
import { ref } from 'vue'

export const user = ref(null)
export const api = axios.create({ baseURL: 'http://127.0.0.1:8000', timeout: 15000 })

api.interceptors.request.use(config => {
  const token = sessionStorage.getItem('hotelToken')
  if (token) config.headers.Authorization = 'Token ' + token
  return config
})

export function clearSession() {
  sessionStorage.removeItem('hotelToken')
  user.value = null
}

api.interceptors.response.use(response => response.data, error => {
  if (error.response?.status === 401) clearSession()
  return Promise.reject(error)
})

export async function loadProfile() {
  user.value = await api.get('/auth/users/me/')
}

export function message(error, labels = {}) {
  const data = error.response?.data
  if (!data) return 'Нет связи с сервером. Проверьте подключение и повторите попытку.'
  if (typeof data !== 'object') return 'Сервер не смог обработать запрос. Повторите попытку.'
  return Object.entries(data).map(([field, detail]) =>
    (labels[field] ? labels[field] + ' — ' : '') + [detail].flat().join(' ')
  ).join(' ')
}
