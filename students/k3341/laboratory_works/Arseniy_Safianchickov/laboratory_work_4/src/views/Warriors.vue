<script>
import WarriorForm from '@/components/WarriorForm.vue'
import WarriorList from '@/components/WarriorList.vue'
import { practice } from '@/warriors'

export default {
  components: { WarriorForm, WarriorList },
  data: () => ({ warriors: [], error: '', loading: false }),
  mounted() { this.fetchWarriors() },
  methods: {
    async fetchWarriors() {
      this.loading = true
      this.error = ''
      try {
        const { data } = await practice.get('/warriors/list/')
        this.warriors = data.results
      } catch {
        this.error = 'Список не обновился. Проверьте сервер практики на порту 8001 и повторите запрос.'
      } finally {
        this.loading = false
      }
    },
  },
}
</script>

<template>
  <article>
    <header>
      <svg width="48" height="56" viewBox="0 0 48 56" fill="none" aria-hidden="true">
        <path d="M24 1 46 8v17q0 17-22 30Q2 42 2 25V8Z" fill="#edc683"/>
        <path d="M24 8 39 13v12q0 12-15 22Q9 37 9 25V13Z" stroke="#174735" stroke-width="2"/>
        <path d="m24 13 3 6-1 11h-4l-1-11Zm-7 17h14v3H17zm5 3h4v6h-4z" fill="#174735"/>
      </svg>
      <div><small>Практика 4.2</small><h1>Воины</h1></div>
    </header>
    <section>
      <h2>Новый воин</h2>
      <warrior-form :loading="loading" @created="fetchWarriors" />
    </section>
    <section aria-live="polite">
      <div class="bar">
        <h2>Список воинов</h2>
        <v-btn color="#176350" variant="text" :loading="loading" @click="fetchWarriors">Обновить</v-btn>
      </div>
      <p v-if="error" role="alert">{{ error }}</p>
      <p v-else-if="!loading && !warriors.length">Список пуст. Добавьте первого воина с помощью формы выше.</p>
      <warrior-list :warriors="warriors" />
    </section>
  </article>
</template>

<style scoped>
article { width: min(800px, 94%); margin: clamp(16px, 5vw, 64px) auto; background: white; border-radius: 18px; box-shadow: 0 5px 25px #163c3010; }
header, section { padding: clamp(18px, 4vw, 32px); }
header, .bar { display: flex; align-items: center; gap: 16px; }
header { background: #123f36; color: white; border-radius: 18px 18px 0 0; }
small { color: #edcc91; }
h1 { line-height: 1.2; }
h2 { font-size: 19px; }
.bar { justify-content: space-between; flex-wrap: wrap; gap: 6px; }
.bar, section > h2 { margin-bottom: 14px; }
section + section { border-top: 1px solid #e1e7e4; }
[role="alert"], :deep([role="alert"]) { color: #a12621; }
@media (max-width: 370px) {
  h2 { font-size: 17px; }
  .bar .v-btn { padding: 0 6px; }
}
</style>
