<script setup lang="ts">
const { data: health } = await useFetch('/api/health/')
</script>

<template>
  <main>
    <h1>Novincolor</h1>
    <p>Backend status: {{ health?.status ?? 'unreachable' }}</p>
  </main>
</template>
