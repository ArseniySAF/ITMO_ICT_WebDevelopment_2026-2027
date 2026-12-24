import { createRouter, createWebHistory } from 'vue-router'
import { collections } from '@/hotel'
import { user, loadProfile } from '@/api'
import Hello from '@/components/Hello.vue'
import Warriors from '@/views/Warriors.vue'
import Auth from '@/views/Auth.vue'
import Profile from '@/views/Profile.vue'
import Records from '@/views/Records.vue'
import Reports from '@/views/Reports.vue'

const router = createRouter({
  history: createWebHistory(),
  routes: [
    { path: '/hi', component: Hello, meta: { practice: true } },
    { path: '/warriors', component: Warriors, meta: { practice: true } },
    { path: '/login', component: Auth, meta: { auth: true } },
    { path: '/register', component: Auth, props: { register: true }, meta: { auth: true } },
    { path: '/profile', component: Profile },
    ...Object.keys(collections).map(kind => ({ path: '/' + kind, component: Records, props: { kind } })),
    { path: '/reports', component: Reports },
    { path: '/quarterly', component: Reports, props: { quarterly: true } },
    { path: '/:pathMatch(.*)*', redirect: '/rooms' },
  ],
  scrollBehavior: () => ({ top: 0 }),
})

router.beforeEach(async to => {
  if (to.meta.practice) return
  if (!user.value && sessionStorage.getItem('hotelToken')) {
    try { await loadProfile() } catch { return to.meta.auth ? true : '/login' }
  }
  if (!user.value) return to.meta.auth ? true : '/login'
  if (to.meta.auth) return user.value.is_staff ? '/rooms' : '/profile'
  if (to.path !== '/profile' && !user.value.is_staff) return '/profile'
})

export default router
