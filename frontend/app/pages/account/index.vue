<script setup lang="ts">
import { Button } from '@/components/ui/button'
import { Skeleton } from '@/components/ui/skeleton'
import type { OrderSummary, Paginated } from '~/types/api'

useSeoMeta({ title: 'داشبورد من' })

const auth = useAuth()
const saved = useAddresses()

// Same cookie-forwarding pattern as the order list. The first page is enough for the overview.
const requestFetch = useRequestFetch()
const { data, status } = await useAsyncData('account:overview', () =>
  requestFetch<Paginated<OrderSummary>>('/api/orders/').catch(() => null),
)

onMounted(() => { if (!saved.loaded.value) saved.load() })

const orders = computed(() => data.value?.results ?? [])
const recent = computed(() => orders.value.slice(0, 3))
const waitingPayment = computed(() => orders.value.filter((o) => o.status === 'pending_payment').length)
const inProgress = computed(() => orders.value.filter((o) => ['paid', 'processing', 'shipped'].includes(o.status)).length)

const needsName = computed(() => !auth.user.value?.first_name || !auth.user.value?.last_name)
const greeting = computed(() => auth.user.value?.first_name || 'دوست عزیز')

const loading = computed(() => status.value === 'pending' && !data.value)
</script>

<template>
  <div class="grid gap-6">
    <header>
      <h1 class="text-2xl font-bold">سلام {{ greeting }} 👋</h1>
      <p class="mt-1 text-sm text-muted-foreground">خلاصه‌ای از سفارش‌ها و اطلاعات حساب شما.</p>
    </header>

    <div
      v-if="needsName"
      class="flex flex-wrap items-center justify-between gap-3 rounded-xl border border-amber-300 bg-amber-50 p-4 text-sm dark:border-amber-500/40 dark:bg-amber-500/10"
    >
      <p>نام و نام خانوادگی شما ثبت نشده است. برای سریع‌تر شدن ثبت سفارش، اطلاعاتتان را کامل کنید.</p>
      <Button as-child size="sm"><NuxtLink to="/account/profile">تکمیل اطلاعات</NuxtLink></Button>
    </div>

    <section aria-label="آمار" class="grid grid-cols-2 gap-3 xl:grid-cols-4">
      <div class="rounded-xl border bg-card p-4">
        <p class="text-sm text-muted-foreground">همه سفارش‌ها</p>
        <Skeleton v-if="loading" class="mt-2 h-8 w-12" />
        <p v-else class="mt-1 text-2xl font-bold">{{ formatNumber(data?.count ?? 0) }}</p>
      </div>
      <div class="rounded-xl border bg-card p-4">
        <p class="text-sm text-muted-foreground">در انتظار پرداخت</p>
        <Skeleton v-if="loading" class="mt-2 h-8 w-12" />
        <p v-else class="mt-1 text-2xl font-bold">{{ formatNumber(waitingPayment) }}</p>
      </div>
      <div class="rounded-xl border bg-card p-4">
        <p class="text-sm text-muted-foreground">در حال انجام</p>
        <Skeleton v-if="loading" class="mt-2 h-8 w-12" />
        <p v-else class="mt-1 text-2xl font-bold">{{ formatNumber(inProgress) }}</p>
      </div>
      <NuxtLink to="/account/addresses" class="rounded-xl border bg-card p-4 transition-shadow hover:shadow-md">
        <p class="text-sm text-muted-foreground">نشانی‌های ذخیره‌شده</p>
        <Skeleton v-if="!saved.loaded.value" class="mt-2 h-8 w-12" />
        <p v-else class="mt-1 text-2xl font-bold">{{ formatNumber(saved.addresses.value.length) }}</p>
      </NuxtLink>
    </section>

    <section class="rounded-2xl border bg-card p-4 sm:p-5" aria-labelledby="recent-orders">
      <div class="mb-4 flex items-center justify-between gap-2">
        <h2 id="recent-orders" class="font-bold">آخرین سفارش‌ها</h2>
        <NuxtLink v-if="orders.length" to="/account/orders" class="text-sm text-primary hover:underline dark:text-brand-orange">
          مشاهده همه
        </NuxtLink>
      </div>

      <div v-if="loading" class="grid gap-3">
        <Skeleton v-for="n in 3" :key="n" class="h-16 rounded-xl" />
      </div>
      <div v-else-if="!recent.length" class="py-8 text-center">
        <p class="font-medium">هنوز سفارشی ثبت نکرده‌اید.</p>
        <Button as-child class="mt-4"><NuxtLink to="/products">شروع خرید</NuxtLink></Button>
      </div>
      <ul v-else class="grid gap-2">
        <li v-for="order in recent" :key="order.number">
          <NuxtLink
            :to="`/account/orders/${encodeURIComponent(order.number)}`"
            class="flex flex-wrap items-center justify-between gap-x-4 gap-y-2 rounded-xl border p-3 transition-colors hover:bg-muted/50"
          >
            <div class="grid gap-0.5">
              <span class="font-bold"><bdi dir="ltr">{{ order.number }}</bdi></span>
              <span class="text-xs text-muted-foreground">{{ formatDate(order.created_at) }} · {{ formatNumber(order.items_count) }} کالا</span>
            </div>
            <span class="rounded-full px-3 py-1 text-xs font-medium" :class="orderStatusClass[order.status] ?? 'bg-muted'">
              {{ order.status_label }}
            </span>
            <span class="text-sm font-bold">{{ formatToman(order.total) }}</span>
          </NuxtLink>
        </li>
      </ul>
    </section>
  </div>
</template>
