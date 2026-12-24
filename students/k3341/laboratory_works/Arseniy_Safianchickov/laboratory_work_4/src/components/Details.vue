<script setup>
import { ref, onMounted } from 'vue'
import { X } from '@lucide/vue'
import { api, message } from '@/api'
import { fullName, labels, today } from '@/hotel'
import Fields from './Fields.vue'

const props = defineProps({ kind: String, row: Object })
const emit = defineEmits(['close'])
const modal = ref()
const items = ref([])
const error = ref('')
const loading = ref(false)
const period = ref({ date_from: today().slice(0, 8) + '01', date_to: today() })
const room = props.kind === 'rooms'
const path = '/api/' + props.kind + '/' + props.row.id + '/'

async function load(filtered) {
  error.value = ''
  loading.value = true
  try {
    if (filtered) {
      items.value = await api.get(path + 'guests/', { params: period.value })
    } else {
      const result = await api.get(path)
      items.value = room ? result.guests : result.rooms
    }
  } catch (e) {
    error.value = message(e, labels)
  } finally {
    loading.value = false
  }
}
onMounted(() => { modal.value.showModal(); load(false) })
</script>

<template>
  <dialog ref="modal" aria-labelledby="detail-title" @close="emit('close')">
    <div class="stack">
      <div class="line">
        <h2 id="detail-title">{{ room ? 'Гости номера' : 'Номера на этаже' }} {{ row.number }}</h2>
        <button class="icon" aria-label="Закрыть" @click="emit('close')"><X /></button>
      </div>
      <form v-if="room" class="stack" @submit.prevent="load(true)">
        <Fields v-model="period" :fields="['date_from', 'date_to']" />
        <div class="actions">
          <v-btn type="submit" class="primary" :disabled="loading">За период</v-btn>
          <v-btn class="secondary" :disabled="loading" @click="load(false)">За всё время</v-btn>
        </div>
      </form>
      <p v-if="error" role="alert">{{ error }}</p>
      <p v-else-if="loading">Загрузка…</p>
      <p v-else-if="!items.length">Записей нет</p>
      <div v-else>
        <div v-for="item in items" :key="item.id" class="result">
          <strong>{{ room ? fullName(item) : '№ ' + item.number }}</strong>
          <span>{{ room ? item.home_city.name : 'Тел. ' + item.phone }}</span>
        </div>
      </div>
    </div>
  </dialog>
</template>
