<script setup>
import { ref } from 'vue'
import { useRouter } from 'vue-router'
import { api, message, user, clearSession } from '@/api'
import PasswordInput from '@/components/PasswordInput.vue'

const router = useRouter()
const email = ref(user.value.email)
const current = ref('')
const password = ref('')
const busy = ref(false)
const error = ref('')
const saved = ref(false)

async function save(changePassword) {
  if (busy.value) return
  busy.value = true
  error.value = ''
  saved.value = false
  try {
    if (changePassword) {
      await api.post('/auth/users/set_password/', { current_password: current.value, new_password: password.value })
      clearSession()
      router.replace('/login?changed=1')
    } else {
      user.value = await api.patch('/auth/users/me/', { email: email.value })
      saved.value = true
    }
  } catch (e) {
    error.value = message(e, { current_password: 'Текущий пароль', new_password: 'Новый пароль' })
  } finally {
    busy.value = false
  }
}
</script>

<template>
  <div class="heading"><h1>Личный кабинет</h1></div>
  <p v-if="!user.is_staff" class="notice">Вам доступен личный кабинет. Для работы с данными гостиницы нужны права администратора.</p>
  <p v-if="error" role="alert">{{ error }}</p>
  <div class="split">
    <form class="panel stack" @submit.prevent="save(false)">
      <h2>Учётная запись</h2>
      <label>Логин<input :value="user.username" readonly autocomplete="username"></label>
      <label>Электронная почта<input v-model.trim="email" required type="email" autocomplete="email" @input="saved = false"></label>
      <v-btn class="primary" type="submit" :disabled="busy">Сохранить почту</v-btn>
      <p v-if="saved" class="success" role="status">Почта сохранена</p>
    </form>
    <form class="panel stack" @submit.prevent="save(true)">
      <h2>Смена пароля</h2>
      <input type="hidden" autocomplete="username" :value="user.username">
      <PasswordInput v-model="current" label="Текущий пароль" current />
      <PasswordInput v-model="password" label="Новый пароль" />
      <v-btn class="primary" type="submit" :disabled="busy">Изменить пароль</v-btn>
      <p>После смены пароля потребуется войти заново.</p>
    </form>
  </div>
</template>
