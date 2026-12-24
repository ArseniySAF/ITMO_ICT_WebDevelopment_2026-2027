<script setup>
import { ref } from 'vue'
import { Eye, EyeOff } from '@lucide/vue'
defineProps({ label: String, current: Boolean })
const password = defineModel()
const visible = ref(false)
</script>

<template>
  <div class="password">
    <label>{{ label }}
      <input v-model="password" :type="visible ? 'text' : 'password'" required
             :placeholder="current ? 'Введите пароль' : 'Не менее 8 символов'"
             :autocomplete="current ? 'current-password' : 'new-password'" :minlength="current ? 1 : 8">
    </label>
    <button class="icon" type="button" :aria-label="visible ? 'Скрыть пароль' : 'Показать пароль'" @click="visible = !visible">
      <EyeOff v-if="visible" /><Eye v-else />
    </button>
  </div>
</template>
