<script setup lang="ts">
import { Button } from '@/components/ui/button'
import { Skeleton } from '@/components/ui/skeleton'
import type { OrderDetail } from '~/types/api'

useSeoMeta({ title: 'نتیجه پرداخت', robots: 'noindex' })

// The bank sends the browser back here: /payment/result?order=NC-1&status=success&token=...
// `status` is only a hint for the first paint; the real state is read from the API.
const route = useRoute()
const router = useRouter()
const { fetchOrder } = useOrders()

const number = typeof route.query.order === 'string' ? route.query.order : ''
const hint = route.query.status === 'success' ? 'success' : 'failed'

const order = ref<OrderDetail | null>(null)
const loading = ref(true)
const loadError = ref('')

onMounted(async () => {
  // Keep the guest token for retrying payment, then drop it from the address bar.
  const urlToken = typeof route.query.token === 'string' ? route.query.token : ''
  if (number && urlToken) storeOrderToken(number, urlToken)
  const token = number ? readOrderToken(number) : ''
  if (urlToken) router.replace({ query: { order: number, status: route.query.status } })

  if (!number) {
    loading.value = false
    loadError.value = 'شماره سفارش مشخص نیست.'
    return
  }
  try {
    order.value = await fetchOrder(number, token || undefined)
  } catch (e) {
    loadError.value = toApiError(e).message
  } finally {
    loading.value = false
  }
})

const paid = computed(() => !!order.value && order.value.status !== 'pending_payment' && order.value.status !== 'cancelled')
</script>

<template>
  <div class="mx-auto max-w-xl text-center">
    <h1 class="mb-6 text-2xl font-bold">نتیجه پرداخت</h1>

    <Skeleton v-if="loading" class="h-40 rounded-xl" />

    <div v-else-if="loadError" class="rounded-xl border border-destructive/40 p-6" role="alert">
      <p class="text-destructive">{{ loadError }}</p>
      <p v-if="hint === 'success'" class="mt-2 text-sm text-muted-foreground">
        اگر مبلغی از حساب شما کسر شده، وضعیت سفارش را بعداً بررسی کنید یا با پشتیبانی تماس بگیرید.
      </p>
    </div>

    <div v-else-if="order" class="rounded-xl border p-6" :role="paid ? 'status' : 'alert'">
      <template v-if="paid">
        <p class="text-lg font-bold text-green-700 dark:text-green-400">پرداخت با موفقیت انجام شد.</p>
        <p class="mt-2 text-sm">سفارش <bdi dir="ltr">{{ order.number }}</bdi> — {{ order.status_label }}</p>
        <p class="mt-1 text-sm text-muted-foreground">مبلغ: {{ formatToman(order.total) }}</p>
      </template>
      <p v-else-if="order.status === 'cancelled'" class="text-lg font-bold text-destructive">
        سفارش لغو شده است.
      </p>
      <template v-else>
        <p class="text-lg font-bold text-destructive">پرداخت انجام نشد.</p>
        <p class="mt-2 text-sm text-muted-foreground">
          سفارش <bdi dir="ltr">{{ order.number }}</bdi> هنوز پرداخت نشده است؛ می‌توانید دوباره تلاش کنید.
        </p>
      </template>
      <div class="mt-5 flex flex-wrap justify-center gap-2">
        <Button as-child :variant="paid ? 'default' : 'outline'">
          <NuxtLink :to="`/order/${encodeURIComponent(order.number)}`">مشاهده سفارش</NuxtLink>
        </Button>
        <Button v-if="order.status === 'pending_payment'" as-child>
          <NuxtLink :to="`/order/${encodeURIComponent(order.number)}`">تلاش دوباره برای پرداخت</NuxtLink>
        </Button>
        <Button as-child variant="ghost"><NuxtLink to="/">بازگشت به فروشگاه</NuxtLink></Button>
      </div>
    </div>
  </div>
</template>
