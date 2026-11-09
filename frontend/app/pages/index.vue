<script setup lang="ts">
const { data: health } = await useFetch('/api/health/')
</script>

<template>
  <section>
    <h1>نوین‌کالر</h1>
    <p>وضعیت بک‌اند: {{ health?.status ?? 'در دسترس نیست' }}</p>
  </section>
</template>
