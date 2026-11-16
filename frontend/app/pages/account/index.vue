<script setup lang="ts">
import type { OrderSummary } from '~/types/api'

type ActiveOrderResponse = { order: OrderSummary | null }

useSeoMeta({ title: 'داشبورد' })

const { user } = useAuth()

// A dedicated endpoint avoids downloading a paginated history just to find the live order.
const requestFetch = useRequestFetch()
const { data, status, error, refresh } = await useAsyncData('account:overview', () =>
  requestFetch<ActiveOrderResponse>('/api/orders/active/'),
)

const orders = computed(() => data.value?.order ? [data.value.order] : [])
const loading = computed(() => status.value === 'pending' && !data.value)
const greeting = computed(() => user.value?.first_name || 'دوست عزیز')
</script>

<template>
  <div class="grid gap-6">
    <header>
      <h1 class="text-2xl font-bold">سلام {{ greeting }} 👋</h1>
      <p class="mt-1 text-sm text-muted-foreground">وضعیت سفارش و میان‌بر به بخش‌های حساب شما.</p>
    </header>

    <AccountLiveOrder
      :orders="orders"
      :loading="loading"
      :error="error ? toApiError(error).message : ''"
      @retry="refresh()"
    />

    <div class="grid gap-3 sm:grid-cols-2">
      <AccountAddressShortcut />
      <AccountProfileShortcut />
    </div>
  </div>
</template>
