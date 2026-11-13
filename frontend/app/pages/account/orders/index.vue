<script setup lang="ts">
import { Button } from '@/components/ui/button'
import { Skeleton } from '@/components/ui/skeleton'
import type { OrderSummary, Paginated } from '~/types/api'

definePageMeta({ middleware: 'auth' })
useSeoMeta({ title: 'سفارش‌های من', robots: 'noindex' })

const route = useRoute()
const page = computed(() => Math.max(1, Number.parseInt(String(route.query.page ?? ''), 10) || 1))

// User-specific data read during SSR: useRequestFetch forwards the browser's cookies to Django.
const requestFetch = useRequestFetch()
const { data, status, error, refresh } = await useAsyncData(
  () => `account:orders:${page.value}`,
  () => requestFetch<Paginated<OrderSummary>>('/api/orders/', { query: { page: page.value > 1 ? page.value : undefined } }),
  { watch: [page] },
)

const statusCode = computed(() => (error.value as any)?.statusCode as number | undefined)
// Session expired between the route guard and this request: sign in again.
if (statusCode.value === 401) {
  useAuth().user.value = null
  await navigateTo({ path: '/login', query: { redirect: route.fullPath } })
}
if (statusCode.value === 404) {
  throw createError({ statusCode: 404, statusMessage: 'صفحه پیدا نشد', fatal: true })
}

const statusClass: Record<string, string> = {
  pending_payment: 'bg-amber-100 text-amber-800 dark:bg-amber-500/20 dark:text-amber-300',
  paid: 'bg-green-100 text-green-800 dark:bg-green-500/20 dark:text-green-300',
  processing: 'bg-blue-100 text-blue-800 dark:bg-blue-500/20 dark:text-blue-300',
  shipped: 'bg-blue-100 text-blue-800 dark:bg-blue-500/20 dark:text-blue-300',
  delivered: 'bg-green-100 text-green-800 dark:bg-green-500/20 dark:text-green-300',
  cancelled: 'bg-red-100 text-red-800 dark:bg-red-500/20 dark:text-red-300',
}

function pageLocation(p: number) {
  const query = { ...route.query }
  if (p <= 1) delete query.page
  else query.page = String(p)
  return { path: route.path, query }
}
</script>

<template>
  <div class="mx-auto max-w-3xl">
    <div class="mb-6 flex items-center justify-between gap-2">
      <h1 class="text-2xl font-bold">سفارش‌های من</h1>
      <NuxtLink to="/account" class="text-sm text-muted-foreground hover:text-foreground">حساب کاربری</NuxtLink>
    </div>

    <div v-if="error && statusCode !== 401" class="rounded-xl border border-destructive/40 p-6 text-center" role="alert">
      <p class="text-destructive">{{ toApiError(error).message }}</p>
      <Button class="mt-3" variant="outline" size="sm" @click="refresh()">تلاش دوباره</Button>
    </div>

    <div v-else-if="status === 'pending' && !data" class="grid gap-3">
      <Skeleton v-for="n in 3" :key="n" class="h-24 rounded-xl" />
    </div>

    <div v-else-if="data && data.results.length === 0" class="rounded-xl border p-10 text-center">
      <p class="font-medium">هنوز سفارشی ثبت نکرده‌اید.</p>
      <Button as-child class="mt-4"><NuxtLink to="/">شروع خرید</NuxtLink></Button>
    </div>

    <template v-else-if="data">
      <ul class="grid gap-3" :class="{ 'opacity-60': status === 'pending' }">
        <li v-for="order in data.results" :key="order.number">
          <NuxtLink
            :to="`/account/orders/${encodeURIComponent(order.number)}`"
            class="flex flex-wrap items-center justify-between gap-3 rounded-xl border p-4 transition-shadow hover:shadow-md"
          >
            <div class="grid gap-1">
              <span class="font-bold"><bdi dir="ltr">{{ order.number }}</bdi></span>
              <span class="text-sm text-muted-foreground">
                {{ formatDate(order.created_at) }} · {{ formatNumber(order.items_count) }} کالا
              </span>
            </div>
            <span class="rounded-full px-3 py-1 text-xs font-medium" :class="statusClass[order.status] ?? 'bg-muted'">
              {{ order.status_label }}
            </span>
            <span class="font-bold">{{ formatToman(order.total) }}</span>
          </NuxtLink>
        </li>
      </ul>

      <nav v-if="data.previous || data.next" class="mt-6 flex items-center justify-between" aria-label="صفحه‌بندی">
        <Button v-if="data.previous" as-child variant="outline" size="sm">
          <NuxtLink :to="pageLocation(page - 1)" rel="prev">صفحه قبل</NuxtLink>
        </Button>
        <span v-else />
        <span class="text-sm text-muted-foreground">صفحه {{ formatNumber(page) }}</span>
        <Button v-if="data.next" as-child variant="outline" size="sm">
          <NuxtLink :to="pageLocation(page + 1)" rel="next">صفحه بعد</NuxtLink>
        </Button>
        <span v-else />
      </nav>
    </template>
  </div>
</template>
