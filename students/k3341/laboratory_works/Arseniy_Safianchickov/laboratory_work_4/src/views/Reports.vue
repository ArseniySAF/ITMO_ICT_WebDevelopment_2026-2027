<script setup>
import { computed, onMounted, ref } from 'vue'
import { api, message } from '@/api'
import { date, display, fetchLists, fullName, labels, money, today } from '@/hotel'
import Fields from '@/components/Fields.vue'

const props = defineProps({ quarterly: Boolean })
const reports = {
  'free-rooms': ['Свободные номера', ['date']],
  arrivals: ['Прибытия из города', ['city']],
  cleaners: ['Кто убирал номер гостя', ['guest', 'weekday', 'date_from', 'date_to']],
  'co-guests': ['Кто жил в те же даты', ['guest', 'date_from', 'date_to']],
  quarterly: ['Квартальный отчёт', ['quarter']],
}
const queries = Object.keys(reports).filter(key => key !== 'quarterly')
const type = ref(props.quarterly ? 'quarterly' : 'free-rooms')
const fields = computed(() => reports[type.value][1])
const lists = ref(null)
const values = ref({
  quarter: Math.ceil(Number(today().slice(5, 7)) / 3), date: today(),
  city: '', guest: '', weekday: '', date_from: '', date_to: '',
})
const result = ref(null)
const loading = ref(false)
const error = ref('')

async function run() {
  error.value = ''
  result.value = null
  loading.value = true
  try {
    if (!props.quarterly && !lists.value) {
      lists.value = await fetchLists(['guests', 'cities', 'floors', 'room-types'])
    }
    const params = {}
    for (const field of fields.value) {
      if (values.value[field] !== '') params[field] = values.value[field]
    }
    result.value = await api.get('/api/reports/' + type.value + '/', { params })
  } catch (e) {
    error.value = message(e, labels)
  } finally {
    loading.value = false
  }
}
onMounted(run)
</script>

<template>
  <div class="heading"><h1>{{ quarterly ? 'Квартальный отчёт' : 'Запросы' }}</h1></div>
  <form class="panel report-form" @submit.prevent="run" @input="result = null; error = ''">
    <fieldset :disabled="loading" :class="{ multi: fields.length > 1 }">
      <label v-if="quarterly">Период
        <select v-model="values.quarter">
          <option v-for="i in 4" :key="i" :value="i">{{ i }} квартал · {{ today().slice(0, 4) }}</option>
        </select>
      </label>
      <template v-else-if="lists">
        <label>Запрос
          <select v-model="type">
            <option v-for="key in queries" :key="key" :value="key">{{ reports[key][0] }}</option>
          </select>
        </label>
        <Fields v-model="values" :lists="lists" :fields="fields" :optional-dates="type === 'cleaners'" />
      </template>
      <v-btn class="primary" type="submit" :loading="loading">{{ quarterly ? 'Сформировать отчёт' : 'Показать' }}</v-btn>
    </fieldset>
  </form>
  <p v-if="error" role="alert">{{ error }}</p>
  <template v-if="result">
    <template v-if="quarterly">
      <div class="income">
        <div>Доход гостиницы<strong>{{ money(result.total_revenue) }}</strong></div>
        <span>{{ date(result.date_from) }} — {{ date(result.date_to) }}</span>
      </div>
      <div class="split breakdown">
        <div class="panel">
          <h2>Доход по номерам</h2>
          <table>
            <thead><tr><th>Номер</th><th>Гостей</th><th class="right">Доход</th></tr></thead>
            <tbody><tr v-for="room in result.rooms" :key="room.id">
              <td>№ {{ room.number }}</td><td>{{ room.guest_count }}</td><td class="right">{{ money(room.revenue) }}</td>
            </tr></tbody>
          </table>
          <p v-if="!result.rooms.length" class="empty">Номеров нет</p>
        </div>
        <div class="panel">
          <h2>Номера по этажам</h2>
          <div v-for="floor in result.floors" :key="floor.id" class="result">
            Этаж {{ floor.number }} <strong>{{ floor.room_count }}</strong>
          </div>
          <p class="hint">Доход включает только завершённые ночи. Если в номере жили несколько гостей, ночь учитывается один раз.</p>
          <p v-if="!result.floors.length">Этажей нет</p>
        </div>
      </div>

    </template>
    <div v-else class="panel" aria-live="polite">
      <template v-if="type === 'free-rooms'">
        <h2>Свободно на {{ date(result.date) }} · {{ result.free_count }}</h2>
        <div v-for="room in result.rooms" :key="room.id" class="result">
          <strong>№ {{ room.number }}</strong>
          <span>{{ display('room_type', room.room_type, lists) }} · этаж {{ display('floor', room.floor, lists) }}</span>
        </div>
      </template>
      <div v-else-if="type === 'arrivals'" class="line">
        <h2>{{ result.city.name }}</h2><strong>Уникальных гостей за всё время — {{ result.guest_count }}</strong>
      </div>
      <p v-else-if="!result.length">По заданным условиям записей нет.</p>
      <template v-else-if="type === 'cleaners'">
        <div v-for="entry in result" :key="entry.id" class="result">
          <strong>{{ fullName(entry.employee) }}</strong>
          <span>№ {{ entry.room_number }} · {{ date(entry.cleaned_on) }}</span>
        </div>
      </template>
      <template v-else>
        <h2>Гости и города проживания</h2>
        <div v-for="guest in result" :key="guest.id" class="result">
          <strong>{{ fullName(guest) }}</strong><span>{{ guest.home_city.name }}</span>
        </div>
      </template>
    </div>
  </template>
</template>
