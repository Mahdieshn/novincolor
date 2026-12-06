<script setup lang="ts">
useSeoMeta({ title: 'جزئیات سفارش' })

const route = useRoute()
</script>

<template>
  <div>
    <NuxtLink to="/account/orders" class="mb-4 inline-block text-sm text-muted-foreground hover:text-foreground">
      ← سفارش‌های من
    </NuxtLink>
    <OrderView :number="String(route.params.number)" owner-only />
  </div>
</template>
