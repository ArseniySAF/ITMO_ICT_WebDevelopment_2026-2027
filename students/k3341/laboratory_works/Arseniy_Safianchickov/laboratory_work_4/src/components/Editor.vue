<script setup>
import { onMounted, ref } from 'vue'
import { X } from '@lucide/vue'
import { api, message } from '@/api'
import { collections, labels, optional, today } from '@/hotel'
import Fields from './Fields.vue'

const props = defineProps({ kind: String, row: Object, action: String, lists: Object, description: String })
const emit = defineEmits(['close', 'saved'])
const modal = ref()
const saving = ref(false)
const error = ref('')
const values = ref({})
const [, add, columns] = collections[props.kind]
const [title, fields] = {
  create: [add, columns],
  edit: ['Изменить запись', columns],
  remove: ['Удалить запись?', []],
  checkout: ['Оформить выезд', ['check_out']],
  dismiss: ['Уволить сотрудника', ['dismissed_on']],
  reschedule: ['Изменить график', ['floor', 'weekday', 'starts_on']],
}[props.action]

for (const field of fields) values.value[field] = props.row[field] ?? ''
if (props.action === 'create') {
  for (const field of ['check_in', 'hired_on', 'cleaned_on', 'starts_on']) {
    if (fields.includes(field)) values.value[field] = today()
  }
}
if (props.action === 'checkout') values.value.check_out = today()
if (props.action === 'dismiss') values.value.dismissed_on = today()
if (props.action === 'reschedule') values.value.starts_on = today()

onMounted(() => modal.value.showModal())

async function save() {
  if (saving.value) return
  const path = '/api/' + props.kind + '/'
  const detail = path + props.row.id + '/'
  const data = { ...values.value }
  for (const key of optional) {
    if (data[key] === '') data[key] = null
  }
  saving.value = true
  error.value = ''
  try {
    if (props.action === 'remove') await api.delete(detail)
    else if (props.action === 'reschedule') await api.post(detail + 'reschedule/', data)
    else if (props.action === 'create') await api.post(path, data)
    else await api.patch(detail, data)
    emit('saved')
  } catch (e) {
    error.value = message(e, labels)
  } finally {
    saving.value = false
  }
}
</script>

<template>
  <dialog ref="modal" aria-labelledby="modal-title" @cancel.prevent="!saving && emit('close')">
    <form class="stack" @submit.prevent="save">
      <div class="line">
        <h2 id="modal-title">{{ title }}</h2>
        <button class="icon" aria-label="Закрыть" type="button" :disabled="saving" @click="emit('close')"><X /></button>
      </div>
      <p v-if="description">{{ description }}</p>
      <p v-if="action === 'remove'" class="notice">После удаления восстановить запись через приложение нельзя.</p>
      <p v-if="action === 'reschedule'">С указанной даты прежнее назначение закончится и начнётся новое.</p>
      <Fields v-if="fields.length" v-model="values" :kind="kind" :fields="fields" :lists="lists"
              :force-required="['checkout', 'dismiss'].includes(action)" />
      <p v-if="values.dismissed_on && !row.dismissed_on" class="notice">Увольнение закроет действующие назначения и отменит будущие. Изменить дату увольнения позже нельзя.</p>
      <p v-if="error" role="alert">{{ error }}</p>
      <footer>
        <v-btn class="secondary" :disabled="saving" @click="emit('close')">Отмена</v-btn>
        <v-btn :class="action === 'remove' ? 'danger' : 'primary'" type="submit" :loading="saving">
          {{ action === 'remove' ? 'Удалить' : 'Сохранить' }}
        </v-btn>
      </footer>
    </form>
  </dialog>
</template>
