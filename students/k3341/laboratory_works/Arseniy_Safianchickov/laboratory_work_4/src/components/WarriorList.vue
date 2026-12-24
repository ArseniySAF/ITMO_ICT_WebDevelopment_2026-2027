<script setup>
import { races } from '@/warriors'
defineProps({ warriors: { type: Array, required: true } })
</script>

<template>
  <ul>
    <li v-for="warrior in warriors" :key="warrior.id">
      <strong>{{ warrior.name }}</strong>
      <span>{{ races[warrior.race] }}</span>
    </li>
  </ul>
</template>

<style scoped>
li { display: flex; align-items: center; justify-content: space-between; gap: 12px; padding: 14px 0; border-top: 1px solid #e1e7e4; }
strong { overflow-wrap: anywhere; }
span { color: #22624f; background: #e6f3eb; padding: 4px 10px; font-size: 14px; border-radius: 6px; }
</style>
