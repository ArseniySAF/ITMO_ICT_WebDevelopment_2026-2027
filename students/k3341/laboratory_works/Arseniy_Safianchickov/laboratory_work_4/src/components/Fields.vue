<script setup>
import { collections, dates, labels, relations, weekdays, optionLabel, optional, today } from '@/hotel'

const props = defineProps({
  fields: Array, lists: Object, kind: String, optionalDates: Boolean, forceRequired: Boolean,
})
const values = defineModel({ required: true })

function inputType(field) {
  if (dates.includes(field)) return 'date'
  if (field === 'capacity' || field === 'daily_rate' || props.kind === 'floors') return 'number'
  return field === 'phone' ? 'tel' : 'text'
}
const required = field => props.forceRequired || !optional.includes(field) && !(props.optionalDates && field.startsWith('date_'))
const max = field => field === 'capacity' ? 3 :
  ['check_in', 'check_out', 'hired_on', 'cleaned_on', 'date'].includes(field) ? today() : undefined
</script>

<template>
  <div class="fields">
    <div v-for="field in fields" :key="field" :class="{ wide: field === 'assignment' }">
      <label>
        <span>{{ kind === 'floors' ? 'Номер этажа' : labels[field] }}<small v-if="!required(field)"> · необязательно</small></span>
        <select v-if="relations[field]" v-model="values[field]" required>
          <option value="" disabled>Выберите из списка</option>
          <option v-for="item in lists[relations[field]]" :key="item.id" :value="item.id">
            {{ optionLabel(relations[field], item, lists) }}
          </option>
        </select>
        <select v-else-if="field === 'weekday'" v-model="values[field]" required>
          <option value="" disabled>Выберите день</option>
          <option v-for="(day, i) in weekdays" :key="day" :value="i + 1">{{ day }}</option>
        </select>
        <input v-else v-model="values[field]" :name="field" :type="inputType(field)" :required="required(field)"
               :max="max(field)" :min="field === 'capacity' ? 1 : field === 'daily_rate' ? 0.01 : undefined"
               :step="field === 'daily_rate' ? '0.01' : undefined">
      </label>
      <router-link v-if="relations[field] && !lists[relations[field]].length" :to="'/' + relations[field]">
        Сначала заполните раздел «{{ collections[relations[field]][0] }}»
      </router-link>
    </div>
  </div>
</template>
