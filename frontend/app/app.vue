<script setup lang="ts">
import { ConfigProvider } from 'reka-ui'

useHead({
  htmlAttrs: { lang: 'fa', dir: 'rtl' },
  titleTemplate: (title) => (title ? `${title} | نوین‌کالر` : 'نوین‌کالر'),
})
</script>

<template>
  <ConfigProvider dir="rtl">
    <NuxtLayout>
      <NuxtPage />
    </NuxtLayout>
  </ConfigProvider>
</template>

<style>
.auth-card {
  max-width: 24rem;
  margin: 2rem auto;
}
.auth-card form {
  display: flex;
  flex-direction: column;
  gap: 0.6rem;
}
.auth-card input {
  padding: 0.6rem;
  font-size: 1rem;
}
.auth-card button {
  padding: 0.6rem;
  font-size: 1rem;
  cursor: pointer;
}
.auth-card .row {
  display: flex;
  justify-content: space-between;
}
.auth-card button.link {
  border: 0;
  background: none;
  color: #1a56db;
  padding: 0;
}
.auth-card button:disabled {
  opacity: 0.6;
  cursor: not-allowed;
}
.error {
  color: #b42318;
}
.ok {
  color: #067647;
}
</style>
