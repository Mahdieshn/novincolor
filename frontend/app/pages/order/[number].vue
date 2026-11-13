<script setup lang="ts">
useSeoMeta({ title: 'سفارش شما', robots: 'noindex' })
const route = useRoute()
</script>

<template>
  <OrderView :number="String(route.params.number)" />
</template>
