<script setup lang="ts">
// Short link used in SMS (https://site/o/<number>). It forwards to the signed-in order page; the `auth` middleware
// there sends a visitor who is not logged in to /login and then back to the order.
useSeoMeta({ robots: 'noindex' })
const route = useRoute()
await navigateTo(`/account/orders/${encodeURIComponent(String(route.params.number))}`, { redirectCode: 302, replace: true })
</script>

<template>
  <div />
</template>
