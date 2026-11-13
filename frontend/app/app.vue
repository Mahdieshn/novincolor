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
