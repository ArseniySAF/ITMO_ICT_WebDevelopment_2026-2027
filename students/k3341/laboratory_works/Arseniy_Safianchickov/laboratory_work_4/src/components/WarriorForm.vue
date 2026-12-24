<script>
import { practice, races } from '@/warriors'

export default {
  props: { loading: Boolean },
  emits: ['created'],
  data: () => ({ races, name: '', race: 's', saving: false, error: '' }),
  methods: {
    async createWarrior() {
      if (this.loading || this.saving || !this.name.trim()) return
      this.error = ''
      this.saving = true
      try {
        await practice.post('/warrior/create1', { name: this.name.trim(), race: this.race })
        this.name = ''
        this.$emit('created')
      } catch (e) {
        const fields = e.response?.data
        this.error = fields?.name?.[0] || fields?.race?.[0] || 'Не удалось создать воина. Проверьте подключение к серверу.'
      } finally {
        this.saving = false
      }
    },
  },
}
</script>

<template>
  <form @submit.prevent="createWarrior">
    <label>Имя
      <input v-model="name" required maxlength="120" placeholder="Имя воина" :disabled="saving">
    </label>
    <label>Раса
      <select v-model="race" required :disabled="saving">
        <option v-for="(label, code) in races" :key="code" :value="code">{{ label }}</option>
      </select>
    </label>
    <v-btn type="submit" height="44" color="#176350" :loading="saving" :disabled="loading || !name.trim()">Создать</v-btn>
    <p v-if="error" role="alert">{{ error }}</p>
  </form>
</template>

<style scoped>
form {
  display: grid;
  grid-template-columns: 1.4fr 1fr auto;
  gap: 14px;
  align-items: end;
}
label { font-size: 14px; font-weight: 600; }
input, select {
  display: block;
  width: 100%;
  margin-top: 6px;
  height: 44px;
  border: 1px solid #becbc7;
  border-radius: 8px;
  padding: 0 12px;
  font: 400 16px system-ui;
  appearance: auto;
}
p { grid-column: 1 / -1; }
@media (max-width: 620px) {
  form { grid-template-columns: 1fr; }
}
</style>
