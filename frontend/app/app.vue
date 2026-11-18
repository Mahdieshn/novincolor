<script setup lang="ts">
import { ConfigProvider } from 'reka-ui'

useBaseHead()
</script>

<template>
  <ConfigProvider dir="rtl">
    <NuxtLayout>
      <NuxtPage />
    </NuxtLayout>
    <AppToasts />
  </ConfigProvider>
</template>
