<script setup lang="ts">
import OrderThumbnails from '@/components/account/OrderThumbnails.vue'
import { Button } from '@/components/ui/button'
import { Skeleton } from '@/components/ui/skeleton'
import type { OrderListItem, Paginated } from '~/types/api'

useSeoMeta({ title: 'سفارش‌های من' })

const route = useRoute()
const page = computed(() => Math.max(1, Number.parseInt(String(route.query.page ?? ''), 10) || 1))

// User-specific data read during SSR: useRequestFetch forwards the browser's cookies to Django.
const requestFetch = useRequestFetch()
const { data, status, error, refresh } = await useAsyncData(
  () => `account:orders:${page.value}`,
  () => requestFetch<Paginated<OrderListItem>>('/api/orders/', { query: { page: page.value > 1 ? page.value : undefined } }),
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

function pageLocation(p: number) {
  const query = { ...route.query }
  if (p <= 1) delete query.page
  else query.page = String(p)
  return { path: route.path, query }
}
</script>

<template>
  <div>
    <h1 class="mb-6 text-2xl font-bold">سفارش‌های من</h1>

    <div v-if="error && statusCode !== 401" class="rounded-xl border border-destructive/40 p-6 text-center" role="alert">
      <p class="text-destructive">{{ toApiError(error).message }}</p>
      <Button class="mt-3" variant="outline" size="sm" @click="refresh()">تلاش دوباره</Button>
    </div>

    <div v-else-if="status === 'pending' && !data" class="grid gap-3">
      <Skeleton v-for="n in 3" :key="n" class="h-28 rounded-xl" />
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
            class="grid gap-3 rounded-xl border bg-card px-2.5 py-3 transition-shadow hover:shadow-md sm:p-4"
          >
            <dl class="flex min-w-0 justify-between gap-0.5 whitespace-nowrap sm:justify-start sm:gap-6">
              <div class="min-w-0">
                <dt class="mb-1 truncate text-[0.625rem] leading-4 text-muted-foreground sm:text-xs">وضعیت</dt>
                <dd class="flex h-6 items-center">
                  <span
                    class="truncate rounded-full px-1 py-1 text-[0.6875rem] leading-4 font-semibold sm:px-3 sm:text-xs"
                    :class="orderStatusClass[order.status] ?? 'bg-muted'"
                    :title="order.status_label"
                  >
                    {{ order.status_label }}
                  </span>
                </dd>
              </div>
              <div class="shrink-0">
                <dt class="mb-1 text-[0.625rem] leading-4 text-muted-foreground sm:text-xs">مبلغ</dt>
                <dd class="flex h-6 items-center text-[0.6875rem] leading-4 font-bold sm:text-sm">{{ formatToman(order.total) }}</dd>
              </div>
              <div class="shrink-0">
                <dt class="mb-1 text-[0.625rem] leading-4 text-muted-foreground sm:text-xs">تاریخ</dt>
                <dd class="flex h-6 items-center text-[0.6875rem] leading-4 sm:text-xs">
                  <time :datetime="order.created_at">{{ formatDate(order.created_at, 'short') }}</time>
                </dd>
              </div>
              <div class="shrink-0">
                <dt class="mb-1 text-[0.625rem] leading-4 text-muted-foreground sm:text-xs">کد سفارش</dt>
                <dd class="flex h-6 items-center text-[0.625rem] leading-4 sm:text-xs">
                  <bdi dir="ltr">{{ order.number }}</bdi>
                </dd>
              </div>
            </dl>
            <OrderThumbnails
              v-if="order.items_preview?.length"
              :items="order.items_preview"
              class="border-t pt-2.5"
            />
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
