<script setup>
import { computed, onMounted, ref } from 'vue'
import { useRoute, useRouter } from 'vue-router'
import { BedDouble, DoorOpen, Users, Pencil, Trash2, Plus, Search, RefreshCw, LogIn, CalendarDays } from '@lucide/vue'
import { message } from '@/api'
import { collections, occupancy, display, fetchLists, fullName, labels, relations, today } from '@/hotel'
import Editor from '@/components/Editor.vue'
import Details from '@/components/Details.vue'

const { kind } = defineProps({ kind: String })
const route = useRoute()
const router = useRouter()
const [title, add, fields] = collections[kind]
const rooms = kind === 'rooms'
const columns = fields.filter(f => !['first_name', 'middle_name'].includes(f))
const headers = { ...labels, last_name: 'ФИО', daily_rate: 'Цена за ночь' }
if (kind === 'floors') headers.number = 'Этаж'
const lists = ref({})
const search = ref('')
const filter = ref('')
const loading = ref(true)
const error = ref('')
const edit = ref(null)
const detail = ref(null)
const feedback = ref('')
const rows = computed(() => lists.value[kind] || [])
const day = ref(today())
const occupied = computed(() => occupancy(lists.value.stays || [], day.value))
const capacity = row => lists.value['room-types'].find(type => type.id === row.room_type)?.capacity
const counts = computed(() => [
  { label: 'Всего номеров', value: rows.value.length, icon: BedDouble, filter: '' },
  { label: 'Свободно', value: rows.value.length - occupied.value.size, icon: DoorOpen, filter: 'free' },
  { label: 'Занято', value: occupied.value.size, icon: Users, filter: 'taken' },
])
function cell(field, row) {
  if (field === 'last_name') return fullName(row)
  return display(field, row[field], lists.value)
}
const visible = computed(() => {
  const q = search.value.trim().toLowerCase()
  return rows.value.filter(row => {
    if (rooms && filter.value && occupied.value.has(row.id) !== (filter.value === 'taken')) return false
    if (kind === 'stays' && filter.value && Boolean(row.check_out) !== (filter.value === 'closed')) return false
    return !q || columns.some(key => String(cell(key, row)).toLowerCase().includes(q))
  })
})

async function load() {
  loading.value = true
  error.value = ''
  const keys = [kind, ...fields.map(f => relations[f]).filter(Boolean)]
  if (rooms) keys.push('stays')
  if (kind === 'room-cleanings') keys.push('employees', 'floors')
  try {
    lists.value = await fetchLists(keys)
    day.value = today()
    if (kind === 'stays' && (route.query.room || route.query.new)) {
      const room = lists.value.rooms.find(r => String(r.id) === route.query.room)
      open('create', room ? { room: room.id } : {})
      router.replace('/stays')
    }
  } catch (e) {
    error.value = message(e)
  } finally {
    loading.value = false
  }
}
function open(action, row = {}) {
  feedback.value = ''
  edit.value = { action, row, description: row.id ? columns.map(f => cell(f, row)).join(' · ') : '' }
}
async function saved() {
  feedback.value = edit.value.action === 'remove' ? 'Запись удалена' : 'Изменения сохранены'
  edit.value = null
  search.value = ''
  filter.value = ''
  await load()
}
onMounted(load)
</script>

<template>
  <div class="heading">
    <h1>{{ title }}</h1>
    <div class="actions">
      <v-btn v-if="rooms" class="secondary" :disabled="loading || !!error" @click="open('create')"><Plus />{{ add }}</v-btn>
      <v-btn v-if="rooms" class="primary" to="/stays?new=1"><LogIn />Заселить гостя</v-btn>
      <v-btn v-else class="primary" :disabled="loading || !!error" @click="open('create')"><Plus />{{ add }}</v-btn>
    </div>
  </div>
  <p v-if="feedback" role="status" class="success">{{ feedback }}</p>
  <p v-if="error" role="alert">{{ error }}</p>
  <div v-if="rooms && lists.rooms" class="stats">
    <button v-for="stat in counts" :key="stat.label" :aria-pressed="filter === stat.filter" @click="filter = stat.filter">
      <component :is="stat.icon" />
      <span>{{ stat.label }}<strong>{{ stat.value }}</strong></span>
    </button>
  </div>
  <div class="panel ledger">
    <div class="tools">
      <div class="search">
        <Search />
        <input v-model="search" type="search" aria-label="Поиск" :placeholder="rooms ? 'Номер, этаж, тип, телефон' : 'Поиск по записям'">
      </div>
      <select v-if="kind === 'stays'" v-model="filter" aria-label="Статус проживания">
        <option value="">Все проживания</option><option value="active">Живут сейчас</option><option value="closed">Выехали</option>
      </select>
      <span v-if="rooms" class="stamp"><CalendarDays />{{ new Date(day).toLocaleDateString('ru-RU', { dateStyle: 'long' }) }}</span>
      <button class="icon" aria-label="Обновить" title="Обновить" :disabled="loading" @click="feedback = ''; load()"><RefreshCw /></button>
    </div>
    <p v-if="loading" class="empty" role="status">Загрузка…</p>
    <p v-else-if="error" class="empty">Нажмите «Обновить», чтобы повторить запрос.</p>
    <div v-else-if="!visible.length" class="empty">
      <p>{{ rows.length ? 'По вашим условиям записей нет' : 'Здесь ещё нет записей' }}</p>
      <button v-if="rows.length" class="link" @click="search = ''; filter = ''">Сбросить фильтры</button>
    </div>
    <table v-else class="records" :aria-label="title">
      <thead><tr>
        <th v-for="field in columns" :key="field">{{ headers[field] }}</th>
        <th v-if="rooms">Занятость</th>
        <th class="right">Действия</th>
      </tr></thead>
      <tbody>
        <tr v-for="row in visible" :key="row.id">
          <td v-for="field in columns" :key="field" :data-label="headers[field]">
            <button v-if="field === 'number'" class="link" :title="rooms ? 'Гости номера' : 'Номера этажа'" @click="detail = row">
              {{ rooms ? '№ ' : 'Этаж ' }}{{ row.number }}
            </button>
            <span v-else>{{ cell(field, row) }}</span>
          </td>
          <td v-if="rooms" data-label="Занятость">
            <span class="badge" :class="{ taken: occupied.has(row.id) }">
              {{ occupied.has(row.id) ? 'Занят · ' + occupied.get(row.id) + '/' + capacity(row) : 'Свободен' }}
            </span>
          </td>
          <td class="commands">
            <div class="actions">
              <router-link v-if="rooms && (occupied.get(row.id) || 0) < capacity(row)" :to="'/stays?room=' + row.id">Заселить</router-link>
              <button v-if="kind === 'stays' && !row.check_out" class="link" @click="open('checkout', row)">Выезд</button>
              <button v-if="kind === 'employees' && !row.dismissed_on" class="link" @click="open('dismiss', row)">Уволить</button>
              <button v-if="kind === 'cleaning-assignments'" class="link" @click="open('reschedule', row)">Сменить график</button>
              <button class="icon" aria-label="Изменить" title="Изменить" @click="open('edit', row)"><Pencil /></button>
              <button class="icon delete" aria-label="Удалить" title="Удалить" @click="open('remove', row)"><Trash2 /></button>
            </div>
          </td>
        </tr>
      </tbody>
    </table>
  </div>
  <p v-if="rooms || kind === 'floors'" class="hint">{{ rooms ? 'Нажмите на номер, чтобы посмотреть историю гостей.' : 'Нажмите на этаж, чтобы посмотреть номера.' }}</p>
  <Editor v-if="edit" v-bind="edit" :kind="kind" :lists="lists" @saved="saved" @close="edit = null" />
  <Details v-if="detail" :row="detail" :kind="kind" @close="detail = null" />
</template>
