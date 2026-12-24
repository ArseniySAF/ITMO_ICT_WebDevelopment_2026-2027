import axios from 'axios'

export const practice = axios.create({ baseURL: 'http://127.0.0.1:8001', timeout: 10000 })
export const races = { s: 'Студент', d: 'Разработчик', t: 'Тимлид' }
