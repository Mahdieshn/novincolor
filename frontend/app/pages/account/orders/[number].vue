<script setup lang="ts">
definePageMeta({ middleware: 'auth' })
useSeoMeta({ title: 'جزئیات سفارش', robots: 'noindex' })

const route = useRoute()
</script>

<template>
  <div class="mx-auto max-w-3xl">
    <NuxtLink to="/account/orders" class="mb-4 inline-block text-sm text-muted-foreground hover:text-foreground">
      ← سفارش‌های من
    </NuxtLink>
    <OrderView :number="String(route.params.number)" />
  </div>
</template>
