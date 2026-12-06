<script setup lang="ts">
import { Package } from '@lucide/vue'
import type { OrderTracking } from '~/types/api'

useSeoMeta({ title: 'پیگیری سفارش' })

const { user } = useAuth()
const code = ref('')
const result = ref<OrderTracking | null>(null)
const detailPath = ref('')
const error = ref('')
const loading = ref(false)

watch(code, () => {
  result.value = null
  error.value = ''
})

async function trackOrder() {
  if (loading.value) return
  const number = toLatinDigits(code.value).trim().toUpperCase()
  result.value = null
  error.value = ''
  loading.value = true

  try {
    result.value = await $fetch<OrderTracking>('/api/orders/track/', { query: { number }, retry: 0 })
    detailPath.value = `/account/orders/${encodeURIComponent(number)}`
  } catch (failure) {
    const status = (failure as { statusCode?: number }).statusCode
    if (status === 400) error.value = 'کد ۸ کاراکتری سفارش را بررسی کنید.'
    else if (status === 404) error.value = 'سفارشی با این کد پیدا نشد.'
    else if (status === 429) error.value = 'تعداد درخواست‌ها زیاد است. کمی بعد دوباره تلاش کنید.'
    else error.value = 'دریافت وضعیت سفارش ممکن نشد. دوباره تلاش کنید.'
  } finally {
    loading.value = false
  }
}
</script>

<template>
  <div class="mx-auto max-w-xl py-4 sm:py-10">
    <section aria-labelledby="tracking-title" class="rounded-2xl border bg-card p-5 sm:p-8">
      <div class="mb-5 grid size-12 place-items-center rounded-xl bg-primary/10 text-primary">
        <Package class="size-6" aria-hidden="true" />
      </div>
      <h1 id="tracking-title" class="font-display text-2xl font-bold sm:text-3xl">پیگیری سفارش</h1>
      <p id="tracking-hint" class="mt-2 text-sm leading-7 text-muted-foreground">
        کد ۸ کاراکتری سفارش را از پیامک یا صفحهٔ ثبت سفارش وارد کنید.
      </p>

      <form class="mt-6 grid gap-2" @submit.prevent="trackOrder">
        <Label for="order-code">کد سفارش</Label>
        <div class="grid gap-3 sm:grid-cols-[minmax(0,1fr)_auto]">
          <Input
            id="order-code"
            v-model="code"
            class="h-11 font-mono uppercase"
            dir="ltr"
            placeholder="K3J9XQ2M"
            autocomplete="off"
            spellcheck="false"
            aria-describedby="tracking-hint"
            :readonly="loading"
            required
          />
          <Button type="submit" size="lg" :disabled="loading">
            {{ loading ? 'در حال بررسی…' : 'مشاهده وضعیت' }}
          </Button>
        </div>
      </form>

      <p v-if="error" class="mt-4 text-sm text-destructive" role="alert">{{ error }}</p>

      <div v-if="result" class="mt-6 flex flex-wrap items-center justify-between gap-4 rounded-xl border bg-muted/50 p-4">
        <div role="status">
          <p class="mb-2 text-sm text-muted-foreground">وضعیت سفارش</p>
          <p class="inline-block rounded-full px-3 py-1 text-sm font-bold" :class="orderStatusClass[result.status]">
            {{ result.status_label }}
          </p>
        </div>
        <Button as-child variant="outline">
          <NuxtLink :to="detailPath">
            {{ user ? 'مشاهده جزئیات سفارش' : 'ورود برای مشاهده جزئیات' }}
          </NuxtLink>
        </Button>
      </div>
    </section>
  </div>
</template>
