<script setup lang="ts">
import { Check, ChevronLeft, MapPin, Plus, UserRound } from '@lucide/vue'
import { Button } from '@/components/ui/button'
import { Skeleton } from '@/components/ui/skeleton'
import type { OrderStatus, OrderSummary, Paginated } from '~/types/api'

useSeoMeta({ title: 'داشبورد' })

const auth = useAuth()
const saved = useAddresses()

// Same cookie-forwarding pattern as the order list. The first page is enough to find the live order.
const requestFetch = useRequestFetch()
const { data, status } = await useAsyncData('account:overview', () =>
  requestFetch<Paginated<OrderSummary>>('/api/orders/').catch(() => null),
)
onMounted(() => { saved.load() })

const orders = computed(() => data.value?.results ?? [])
const loading = computed(() => status.value === 'pending' && !data.value)

// The steps an order moves through, in order. A cancelled order is not "active".
const steps: { status: OrderStatus; label: string }[] = [
  { status: 'pending_payment', label: 'در انتظار پرداخت' },
  { status: 'paid', label: 'پرداخت‌شده' },
  { status: 'processing', label: 'آماده‌سازی' },
  { status: 'shipped', label: 'ارسال‌شده' },
]
// Orders come newest first, so the first one still moving is the one the customer is waiting for.
const active = computed(() => orders.value.find((o) => steps.some((s) => s.status === o.status)) ?? null)
const currentStep = computed(() => steps.findIndex((s) => s.status === active.value?.status))
const lastOrder = computed(() => orders.value[0] ?? null)

const user = auth.user
const greeting = computed(() => user.value?.first_name || 'دوست عزیز')
const fullName = computed(() => `${user.value?.first_name ?? ''} ${user.value?.last_name ?? ''}`.trim())

// Profile completeness: name, family name, email.
const profileFields = computed(() => [user.value?.first_name, user.value?.last_name, user.value?.email].filter(Boolean).length)
const profileComplete = computed(() => profileFields.value === 3)

// Newest saved address (the list endpoint returns newest first).
const lastAddress = computed(() => saved.addresses.value[0] ?? null)
</script>

<template>
  <div class="grid gap-6">
    <header>
      <h1 class="text-2xl font-bold">سلام {{ greeting }} 👋</h1>
      <p class="mt-1 text-sm text-muted-foreground">وضعیت سفارش و میان‌بر به بخش‌های حساب شما.</p>
    </header>

    <!-- 1. The order the customer is waiting for -->
    <section class="rounded-2xl border bg-card p-4 sm:p-5" aria-labelledby="live-order">
      <div v-if="loading" class="grid gap-4">
        <Skeleton class="h-6 w-40" />
        <Skeleton class="h-16 rounded-xl" />
      </div>

      <template v-else-if="active">
        <div class="flex flex-wrap items-center justify-between gap-x-4 gap-y-1">
          <h2 id="live-order" class="font-bold">سفارش در جریان</h2>
          <p class="text-sm text-muted-foreground">
            سفارش <bdi dir="ltr" class="font-medium text-foreground">{{ active.number }}</bdi>
            · {{ formatDate(active.created_at) }}
          </p>
        </div>

        <ol class="mt-6 grid grid-cols-4" aria-label="مراحل سفارش">
          <li
            v-for="(step, i) in steps" :key="step.status"
            class="relative flex flex-col items-center gap-2 text-center"
            :aria-current="i === currentStep ? 'step' : undefined"
          >
            <!-- line back to the previous step (line starts at this step centre and runs right, to the previous step) -->
            <span
              v-if="i > 0"
              class="absolute left-1/2 top-[1.0625rem] h-0.5 w-full"
              :class="i <= currentStep ? 'bg-primary' : 'bg-border'"
              aria-hidden="true"
            />
            <span
              class="relative z-10 grid size-9 place-items-center rounded-full border-2 text-sm font-bold"
              :class="i < currentStep
                ? 'border-primary bg-primary text-primary-foreground'
                : i === currentStep
                  ? 'border-primary bg-card text-primary ring-4 ring-primary/15'
                  : 'border-border bg-card text-muted-foreground'"
            >
              <Check v-if="i < currentStep" class="size-4" aria-hidden="true" />
              <template v-else>{{ formatNumber(i + 1) }}</template>
            </span>
            <span class="text-[0.7rem] leading-4 sm:text-xs" :class="i === currentStep ? 'font-bold' : 'text-muted-foreground'">
              {{ step.label }}
            </span>
          </li>
        </ol>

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

    <!-- 2. Shortcuts to the other sections -->
    <div class="grid gap-3 sm:grid-cols-2">
      <NuxtLink
        to="/account/addresses"
        class="flex items-start gap-3 rounded-2xl border bg-card p-4 transition-colors hover:bg-muted/50"
      >
        <span class="grid size-10 shrink-0 place-items-center rounded-full bg-primary/10 text-primary dark:text-brand-orange" aria-hidden="true">
          <MapPin class="size-5" />
        </span>
        <span class="min-w-0 grow">
          <span class="block text-xs leading-5 text-muted-foreground">نشانی‌های من</span>
          <template v-if="!saved.loaded.value"><Skeleton class="mt-1 h-5 w-32" /></template>
          <template v-else-if="lastAddress">
            <span class="block truncate font-bold">{{ lastAddress.province_name }}، {{ lastAddress.city_name }}</span>
            <span class="block truncate text-sm text-muted-foreground">{{ lastAddress.address }}</span>
          </template>
          <span v-else class="mt-1 flex items-center gap-1 font-bold text-primary dark:text-brand-orange">
            <Plus class="size-4" aria-hidden="true" /> افزودن نشانی
          </span>
        </span>
        <ChevronLeft class="mt-3 size-4 shrink-0 text-muted-foreground" aria-hidden="true" />
      </NuxtLink>

      <NuxtLink
        to="/account/profile"
        class="flex items-start gap-3 rounded-2xl border bg-card p-4 transition-colors hover:bg-muted/50"
      >
        <span class="grid size-10 shrink-0 place-items-center rounded-full bg-primary/10 text-primary dark:text-brand-orange" aria-hidden="true">
          <UserRound class="size-5" />
        </span>
        <span class="min-w-0 grow">
          <span class="block text-xs leading-5 text-muted-foreground">نمایهٔ من</span>
          <template v-if="profileComplete">
            <span class="block truncate font-bold">{{ fullName }}</span>
            <span class="block truncate text-sm text-muted-foreground"><bdi dir="ltr">{{ user?.email }}</bdi></span>
          </template>
          <template v-else>
            <span class="block font-bold">نمایه را کامل کنید</span>
            <span class="mt-2 flex items-center gap-2">
              <span class="h-1.5 grow overflow-hidden rounded-full bg-muted" aria-hidden="true">
                <span class="block h-full rounded-full bg-primary dark:bg-brand-orange" :style="{ width: `${(profileFields / 3) * 100}%` }" />
              </span>
              <span class="text-xs text-muted-foreground">{{ formatNumber(profileFields) }} از {{ formatNumber(3) }}</span>
            </span>
          </template>
        </span>
        <ChevronLeft class="mt-3 size-4 shrink-0 text-muted-foreground" aria-hidden="true" />
      </NuxtLink>
    </div>
  </div>
</template>
