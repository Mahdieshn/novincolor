<script setup lang="ts">
import type { OrderSummary, Paginated } from '~/types/api'

useSeoMeta({ title: 'داشبورد' })

const { user } = useAuth()

// Same cookie-forwarding pattern as the order list. The first page is enough to find the live order.
const requestFetch = useRequestFetch()
const { data, status } = await useAsyncData('account:overview', () =>
  requestFetch<Paginated<OrderSummary>>('/api/orders/').catch(() => null),
)

const orders = computed(() => data.value?.results ?? [])
const loading = computed(() => status.value === 'pending' && !data.value)
const greeting = computed(() => user.value?.first_name || 'دوست عزیز')
</script>

<template>
  <div class="grid gap-6">
    <header>
      <h1 class="text-2xl font-bold">سلام {{ greeting }} 👋</h1>
      <p class="mt-1 text-sm text-muted-foreground">وضعیت سفارش و میان‌بر به بخش‌های حساب شما.</p>
    </header>

    <AccountLiveOrder :orders="orders" :loading="loading" />

    <div class="grid gap-3 sm:grid-cols-2">
      <AccountAddressShortcut />
      <AccountProfileShortcut />
    </div>
  </div>
</template>
