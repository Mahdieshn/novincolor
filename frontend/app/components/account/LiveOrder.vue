<script setup lang="ts">
import { Button } from '@/components/ui/button'
import { Skeleton } from '@/components/ui/skeleton'
import type { OrderSummary } from '~/types/api'

// The order the customer is waiting for, or an empty state when nothing is on its way.
const props = defineProps<{ orders: OrderSummary[]; loading: boolean; error: string }>()
const emit = defineEmits<{ retry: [] }>()

// Orders come newest first, so the first one still moving is the one being waited for.
const active = computed(() => props.orders.find((o) => ORDER_STEPS.some((s) => s.status === o.status)) ?? null)
const lastOrder = computed(() => props.orders[0] ?? null)
</script>

<template>
  <section class="rounded-2xl border bg-card p-4 sm:p-5" aria-labelledby="live-order">
    <div v-if="loading" class="grid gap-4">
      <Skeleton class="h-6 w-40" />
      <Skeleton class="h-16 rounded-xl" />
    </div>

    <div v-else-if="error" class="py-6 text-center" role="alert">
      <h2 id="live-order" class="font-bold">دریافت سفارش‌ها ناموفق بود</h2>
      <p class="mt-1 text-sm text-muted-foreground">{{ error }}</p>
      <Button type="button" class="mt-4" variant="outline" size="sm" @click="emit('retry')">تلاش دوباره</Button>
    </div>

    <template v-else-if="active">
      <div class="flex flex-wrap items-center justify-between gap-x-4 gap-y-1">
        <h2 id="live-order" class="font-bold">سفارش در جریان</h2>
        <p class="text-sm text-muted-foreground">
          سفارش <bdi dir="ltr" class="font-medium text-foreground">{{ active.number }}</bdi>
          · {{ formatDate(active.created_at) }}
        </p>
      </div>

      <AccountOrderSteps :status="active.status" />

      <div class="mt-6 flex flex-wrap items-center justify-between gap-3 border-t pt-4">
        <p class="text-sm">
          {{ formatNumber(active.items_count) }} کالا · <span class="font-bold">{{ formatToman(active.total) }}</span>
        </p>
        <Button as-child :variant="active.status === 'pending_payment' ? 'default' : 'outline'" size="sm">
          <NuxtLink :to="`/account/orders/${encodeURIComponent(active.number)}`">
            {{ active.status === 'pending_payment' ? 'پرداخت سفارش' : 'جزئیات سفارش' }}
          </NuxtLink>
        </Button>
      </div>
    </template>

    <div v-else class="py-6 text-center">
      <h2 id="live-order" class="font-bold">سفارش در جریان ندارید</h2>
      <p class="mt-1 text-sm text-muted-foreground">
        {{ lastOrder ? 'همهٔ سفارش‌های قبلی شما تکمیل یا لغو شده‌اند.' : 'هنوز سفارشی ثبت نکرده‌اید.' }}
      </p>
      <div class="mt-4 flex flex-wrap justify-center gap-2">
        <Button as-child size="sm"><NuxtLink to="/products">شروع خرید</NuxtLink></Button>
        <Button v-if="lastOrder" as-child variant="outline" size="sm"><NuxtLink to="/account/orders">سفارش‌های من</NuxtLink></Button>
      </div>
    </div>
  </section>
</template>
