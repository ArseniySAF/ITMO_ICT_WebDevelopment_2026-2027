<script setup>
import { ref } from 'vue'
import { useRouter } from 'vue-router'
import { ArrowRight } from '@lucide/vue'
import { api, loadProfile, message } from '@/api'
import PasswordInput from '@/components/PasswordInput.vue'
import Brand from '@/components/Brand.vue'

const props = defineProps({ register: Boolean })
const router = useRouter()
const username = ref('')
const password = ref('')
const email = ref('')
const busy = ref(false)
const error = ref('')

async function submit() {
  if (busy.value) return
  busy.value = true
  error.value = ''
  const credentials = { username: username.value, password: password.value }
  try {
    if (props.register) {
      await api.post('/auth/users/', { ...credentials, email: email.value })
      return router.replace('/login?registered=1')
    }
    const result = await api.post('/auth/token/login/', credentials)
    sessionStorage.setItem('hotelToken', result.auth_token)
    await loadProfile()
    router.replace('/')
  } catch (e) {
    error.value = message(e, { username: 'Логин', password: 'Пароль', email: 'Почта' })
  } finally {
    busy.value = false
  }
}
</script>

<template>
  <div class="auth">
    <div class="landscape"></div>
    <div class="signin">
      <form @submit.prevent="submit">
        <Brand />
        <h1>{{ register ? 'Регистрация' : 'Вход в систему' }}</h1>
        <p v-if="register">Создайте учётную запись для доступа к личному кабинету.</p>
        <p v-else-if="$route.query.registered" class="success">Аккаунт создан. Войдите с новым логином и паролем.</p>
        <p v-else-if="$route.query.changed" class="success">Пароль изменён. Войдите с новым паролем.</p>
        <p v-else>Введите данные своей учётной записи.</p>
        <label>Логин<input v-model.trim="username" required autocomplete="username" placeholder="Введите логин" maxlength="150"></label>
        <label v-if="register">Электронная почта<input v-model.trim="email" type="email" required autocomplete="email" placeholder="name@example.com"></label>
        <PasswordInput v-model="password" label="Пароль" :current="!register" />
        <p v-if="error" role="alert">{{ error }}</p>
        <v-btn class="primary" type="submit" :loading="busy" block>
          {{ register ? 'Создать аккаунт' : 'Войти' }} <ArrowRight />
        </v-btn>
        <div class="switch">{{ register ? 'Уже есть аккаунт?' : 'Нет аккаунта?' }}
          <router-link :to="register ? '/login' : '/register'">{{ register ? 'Войти' : 'Зарегистрироваться' }}</router-link>
        </div>
      </form>
    </div>
  </div>
</template>
