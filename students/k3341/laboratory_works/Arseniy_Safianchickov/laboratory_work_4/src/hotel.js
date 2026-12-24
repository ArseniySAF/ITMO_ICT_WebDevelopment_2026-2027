import { api } from './api.js'

export const weekdays = ['Понедельник', 'Вторник', 'Среда', 'Четверг', 'Пятница', 'Суббота', 'Воскресенье']
export const today = () => new Date().toLocaleDateString('sv-SE', { timeZone: 'Europe/Moscow' })
export const date = value => value ? value.split('-').reverse().join('.') : '—'
export const money = value => Number(value).toLocaleString('ru-RU', { style: 'currency', currency: 'RUB' })
export const fullName = person => [person.last_name, person.first_name, person.middle_name].filter(Boolean).join(' ')

const person = ['last_name', 'first_name', 'middle_name']
export const collections = {
  rooms: ['Номера', 'Добавить номер', ['number', 'floor', 'room_type', 'phone']],
  stays: ['Проживания', 'Заселить гостя', ['guest', 'room', 'arrival_city', 'check_in', 'check_out']],
  guests: ['Гости', 'Добавить гостя', [...person, 'passport_number', 'home_city']],
  employees: ['Сотрудники', 'Принять на работу', [...person, 'hired_on', 'dismissed_on']],
  'cleaning-assignments': ['График уборки', 'Назначить уборку', ['employee', 'floor', 'weekday', 'starts_on', 'ends_on']],
  'room-cleanings': ['Журнал уборок', 'Отметить уборку', ['assignment', 'room', 'cleaned_on']],
  floors: ['Этажи', 'Добавить этаж', ['number']],
  'room-types': ['Типы номеров', 'Добавить тип', ['name', 'capacity']],
  'room-rates': ['Тарифы', 'Добавить тариф', ['room_type', 'starts_on', 'daily_rate']],
  cities: ['Города', 'Добавить город', ['name']],
}

export const labels = {
  number: 'Номер', floor: 'Этаж', room_type: 'Тип номера', phone: 'Телефон', room: 'Номер',
  guest: 'Гость', arrival_city: 'Город прибытия', check_in: 'Заезд', check_out: 'Выезд',
  last_name: 'Фамилия', first_name: 'Имя', middle_name: 'Отчество', passport_number: 'Номер паспорта',
  home_city: 'Город проживания', hired_on: 'Дата приёма', dismissed_on: 'Дата увольнения',
  employee: 'Сотрудник', weekday: 'День недели', starts_on: 'Действует с', ends_on: 'Дата окончания',
  assignment: 'Назначение', cleaned_on: 'Дата уборки', name: 'Название', capacity: 'Число мест',
  daily_rate: 'Цена за ночь, ₽', city: 'Город прибытия', date: 'Дата',
  date_from: 'Начало периода', date_to: 'Конец периода',
}
export const relations = {
  room: 'rooms', floor: 'floors', room_type: 'room-types', guest: 'guests',
  employee: 'employees', assignment: 'cleaning-assignments', home_city: 'cities',
  arrival_city: 'cities', city: 'cities',
}
export const dates = ['date', 'date_from', 'date_to', 'check_in', 'check_out', 'hired_on', 'dismissed_on', 'cleaned_on', 'starts_on', 'ends_on']
export const optional = ['middle_name', 'check_out', 'dismissed_on', 'ends_on']

export async function fetchLists(keys) {
  const entries = await Promise.all([...new Set(keys)].map(async key => [key, await api.get('/api/' + key + '/')]))
  return Object.fromEntries(entries)
}

export function optionLabel(key, row, lists) {
  if (key === 'guests') return fullName(row) + ' · ' + row.passport_number.slice(-4)
  if (key === 'employees') return fullName(row) + ' · № ' + row.id
  if (key === 'cleaning-assignments') {
    const employee = display('employee', row.employee, lists)
    const floor = display('floor', row.floor, lists)
    return employee + ' · этаж ' + floor + ' · ' + weekdays[row.weekday - 1] + ' · с ' + date(row.starts_on)
  }
  return row.name ?? row.number
}

export function display(field, value, lists) {
  if (value == null || value === '') return '—'
  if (field === 'weekday') return weekdays[value - 1]
  if (field === 'daily_rate') return money(value)
  if (dates.includes(field)) return date(value)
  const key = relations[field]
  if (!key) return value
  const row = lists[key].find(item => item.id === value)
  return row ? optionLabel(key, row, lists) : 'Запись недоступна'
}

export function occupancy(stays, day) {
  const counts = new Map()
  for (const stay of stays) {
    if (stay.check_in <= day && (!stay.check_out || stay.check_out > day)) {
      counts.set(stay.room, (counts.get(stay.room) || 0) + 1)
    }
  }
  return counts
}
