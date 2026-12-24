<script setup>
import { ref, watch, onUnmounted } from 'vue'
import { useRoute, useRouter } from 'vue-router'
import { BedDouble, Users, BookOpen, BriefcaseBusiness, CalendarDays, Brush, Layers, Tags, Coins, MapPin, ChartColumn, Search, LogOut, Menu, X, CircleUserRound } from '@lucide/vue'
import { user, clearSession, api, message } from './api'
import { collections } from './hotel'
import Brand from './components/Brand.vue'
import './hotel.css'

const groups = {
  'Размещение': { rooms: BedDouble, stays: BookOpen, guests: Users },
  'Персонал': { employees: BriefcaseBusiness, 'cleaning-assignments': CalendarDays, 'room-cleanings': Brush },
  'Справочники': { floors: Layers, 'room-types': Tags, 'room-rates': Coins, cities: MapPin },
  'Аналитика': { reports: Search, quarterly: ChartColumn },
}
const titles = { reports: 'Запросы', quarterly: 'Квартальный отчёт' }
const opened = ref(false)
const compact = window.matchMedia('(max-width: 1020px)')
function closeMenu() { opened.value = false }
compact.addEventListener('change', closeMenu)
onUnmounted(() => compact.removeEventListener('change', closeMenu))
const error = ref('')
const route = useRoute()
const router = useRouter()
watch(() => route.path, () => { opened.value = false; error.value = '' })
watch(user, account => {
  if (!account && !route.meta.auth && !route.meta.practice) {
    router.replace('/login')
  }
}, { flush: 'sync' })

async function logout() {
  try {
    await api.post('/auth/token/logout/')
    clearSession()
  } catch (e) {
    closeMenu()
    error.value = message(e)
  }
}
</script>

<template>
  <v-app>
    <v-main v-if="route.meta.practice || route.meta.auth" :class="{ hotel: route.meta.auth }">
      <router-view :key="route.path" />
    </v-main>
    <div v-else-if="user" class="hotel shell" :class="{ personal: !user.is_staff }" @keydown.esc="opened = false">
      <header class="mobile">
        <Brand />
        <button v-if="user.is_staff" class="icon" aria-label="Меню" :aria-expanded="opened" @click="opened = !opened">
          <X v-if="opened" /><Menu v-else />
        </button>
        <button v-else class="icon" title="Выйти" aria-label="Выйти" @click="logout"><LogOut /></button>
      </header>
      <button v-if="opened" class="veil" aria-label="Закрыть меню" @click="opened = false"></button>
      <aside v-if="user.is_staff" :class="{ opened }">
        <Brand />
        <nav>
          <section v-for="(links, title) in groups" :key="title">
            <h2>{{ title }}</h2>
            <router-link v-for="(icon, path) in links" :key="path" :to="'/' + path" @click="opened = false">
              <component :is="icon" />{{ titles[path] || collections[path][0] }}
            </router-link>
          </section>
        </nav>
        <div class="account">
          <router-link to="/profile" title="Личный кабинет" @click="opened = false">
            <CircleUserRound /><span>{{ user.username }}<small>Личный кабинет</small></span>
          </router-link>
          <button class="icon" title="Выйти" aria-label="Выйти" @click="logout"><LogOut /></button>
        </div>
      </aside>
      <v-main class="page" :inert="opened">
        <p v-if="error" role="alert">{{ error }}</p>
        <router-view :key="route.path" />
      </v-main>
    </div>
  </v-app>
</template>

<style>
.v-application {
  font-family: system-ui, sans-serif;
  color: #172e2a;
  background: #f3f5f2;
}
.v-btn {
  text-transform: none;
  letter-spacing: normal;
  font-weight: 600;
}
</style>
