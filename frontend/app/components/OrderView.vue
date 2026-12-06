<script setup lang="ts">
import {
  AlertDialogAction, AlertDialogCancel, AlertDialogContent, AlertDialogDescription,
  AlertDialogOverlay, AlertDialogPortal, AlertDialogRoot, AlertDialogTitle, AlertDialogTrigger,
} from 'reka-ui'
import { Button } from '@/components/ui/button'
import { Skeleton } from '@/components/ui/skeleton'
import type { OrderDetail, PaymentGateway } from '~/types/api'

const props = defineProps<{ number: string; ownerOnly?: boolean }>()
const number = computed(() => props.number)
const { fetchOrder, fetchPaymentGateways, cancelOrder, pay, redirectToGateway } = useOrders()

const order = ref<OrderDetail | null>(null)
const loading = ref(true)
const loadError = ref('')
const gateway = ref('')
const gateways = ref<PaymentGateway[]>([])
const hasAutomaticGateway = computed(() => gateways.value.some(({ manual_only }) => !manual_only))
const selectedGateway = computed(() => gateway.value || (hasAutomaticGateway.value ? undefined : gateways.value[0]?.code))
const simulating = computed(() => gateways.value.some(({ code, manual_only }) => code === selectedGateway.value && manual_only))
const gatewaysLoading = ref(false)
const gatewaysError = ref(false)
const paying = ref(false)
const cancelling = ref(false)
const cancellationRetryTime = ref('')
const toast = useToast()
let token = ''

// Client only: the guest token lives in sessionStorage, and a signed-in owner is identified by the session cookie.
async function load() {
  loading.value = true
  loadError.value = ''
  try {
    order.value = await fetchOrder(number.value, token || undefined)
    if (order.value.status === 'pending_payment') void loadGateways()
  } catch (e: any) {
    order.value = null
    loadError.value = (e?.statusCode ?? e?.response?.status) === 404
      ? props.ownerOnly
        ? 'این سفارش در حساب شما پیدا نشد.'
        : 'سفارش پیدا نشد. اگر بدون ورود سفارش داده‌اید، دسترسی از طریق این مرورگر فقط ۲۴ ساعت معتبر است؛ برای دیدن سفارش وارد حساب خود شوید.'
      : toApiError(e).message
  } finally {
    loading.value = false
  }
}

async function loadGateways() {
  gatewaysLoading.value = true
  gatewaysError.value = false
  try {
    gateways.value = await fetchPaymentGateways()
    if (!gateways.value.some(({ code }) => code === gateway.value)) gateway.value = ''
  } catch {
    gatewaysError.value = true
  } finally {
    gatewaysLoading.value = false
  }
}

onMounted(() => {
  if (!props.ownerOnly) token = readOrderToken(number.value)
  load()
})

async function startPayment() {
  if (paying.value || cancelling.value || gatewaysLoading.value || gatewaysError.value || !gateways.value.length) return
  paying.value = true
  try {
    redirectToGateway(await pay(number.value, selectedGateway.value, token || undefined))
  } catch (e: any) {
    const status = e?.statusCode ?? e?.response?.status
    toast.error(status === 404
      ? 'دسترسی به این سفارش ممکن نیست. صفحه را دوباره باز کنید یا وارد حساب خود شوید.'
      : status === 502
        ? 'اتصال به درگاه برقرار نشد. کمی بعد دوباره تلاش کنید.'
        : toApiError(e).message, 5000)
    paying.value = false
    if (status === 400 || status === 503) void loadGateways()
  }
}

async function confirmCancellation() {
  if (paying.value || cancelling.value || order.value?.status !== 'pending_payment') return
  cancelling.value = true
  cancellationRetryTime.value = ''
  try {
    order.value = await cancelOrder(number.value, token || undefined)
  } catch (e: any) {
    const status = e?.statusCode ?? e?.response?.status
    const { message, retryAfter } = toApiError(e)
    if (status === 409 && retryAfter) {
      const retryAt = Math.ceil((Date.now() + retryAfter * 1000) / 60_000) * 60_000
      cancellationRetryTime.value = new Intl.DateTimeFormat('fa-IR', {
        hour: '2-digit', minute: '2-digit', timeZone: 'Asia/Tehran',
      }).format(retryAt)
      return
    }
    toast.error(status === 404
      ? 'دسترسی به این سفارش ممکن نیست. صفحه را دوباره باز کنید یا وارد حساب خود شوید.'
      : message, 5000)
    if (status === 409) await load()
  } finally {
    cancelling.value = false
  }
}
</script>

<template>
  <div class="mx-auto max-w-3xl">
    <h1 class="mb-6 text-2xl font-bold">
      سفارش <bdi dir="ltr">{{ number }}</bdi>
    </h1>

    <div v-if="loading" class="grid gap-3">
      <Skeleton class="h-24 rounded-xl" />
      <Skeleton class="h-40 rounded-xl" />
    </div>

    <div v-else-if="loadError" class="rounded-xl border border-destructive/40 p-6 text-center" role="alert">
      <p class="text-destructive">{{ loadError }}</p>
      <Button class="mt-3" variant="outline" size="sm" @click="load()">تلاش دوباره</Button>
    </div>

    <div v-else-if="order" class="grid gap-6">
      <section class="rounded-xl border p-4">
        <p class="text-sm text-muted-foreground">وضعیت سفارش</p>
        <p class="text-lg font-bold" aria-live="polite">{{ order.status_label }}</p>
      </section>

      <section class="rounded-xl border p-4">
        <h2 class="mb-3 font-bold">کالاها</h2>
        <ul class="grid gap-3">
          <li v-for="(item, i) in order.items" :key="i" class="flex items-center gap-3 text-sm">
            <div class="size-14 shrink-0 overflow-hidden rounded-lg bg-muted">
              <img v-if="item.image" :src="item.image.url" :alt="item.image.alt || item.name" width="56" height="56" loading="lazy" class="size-full object-cover">
            </div>
            <div class="min-w-0 flex-1">
              <NuxtLink v-if="item.slug" :to="productPath(item.slug)" class="hover:underline">{{ item.name }}</NuxtLink>
              <span v-else>{{ item.name }}</span>
              <p class="text-muted-foreground">{{ formatNumber(item.quantity) }} × {{ formatToman(item.unit_price) }}</p>
            </div>
            <span class="shrink-0 font-medium">{{ formatToman(item.line_total) }}</span>
          </li>
        </ul>
        <dl class="mt-4 grid gap-1 border-t pt-3 text-sm">
          <div class="flex justify-between"><dt class="text-muted-foreground">جمع کالاها</dt><dd>{{ formatToman(order.subtotal) }}</dd></div>
          <div class="flex justify-between">
            <dt class="text-muted-foreground">هزینه ارسال</dt>
            <dd>{{ order.shipping_cost === 0 ? 'رایگان' : formatToman(order.shipping_cost) }}</dd>
          </div>
          <div class="flex justify-between text-base font-bold"><dt>{{ order.status === 'pending_payment' ? 'مبلغ قابل پرداخت' : 'مبلغ کل' }}</dt><dd>{{ formatToman(order.total) }}</dd></div>
        </dl>
      </section>

      <section v-if="order.shipping && order.customer" class="rounded-xl border p-4 text-sm">
        <h2 class="mb-2 font-bold">تحویل</h2>
        <p>{{ order.customer.first_name }} {{ order.customer.last_name }} — <bdi dir="ltr">{{ order.customer.phone }}</bdi></p>
        <p class="text-muted-foreground">{{ order.shipping.province }}، {{ order.shipping.city }}، {{ order.shipping.address }}</p>
        <p v-if="order.shipping.postal_code" class="text-muted-foreground">کد پستی: <bdi dir="ltr">{{ order.shipping.postal_code }}</bdi></p>
        <p v-if="order.recipient" class="mt-2">
          تحویل‌گیرنده: {{ order.recipient.first_name }} {{ order.recipient.last_name }} — <bdi dir="ltr">{{ order.recipient.phone }}</bdi>
        </p>
      </section>

      <section v-if="order.status === 'pending_payment'" class="rounded-xl border p-4">
        <h2 class="mb-3 font-bold">پرداخت</h2>
        <p v-if="gatewaysLoading" class="text-sm text-muted-foreground" role="status">در حال دریافت درگاه‌های پرداخت…</p>
        <div v-else-if="gatewaysError || !gateways.length" role="status">
          <p class="text-sm text-muted-foreground">
            {{ gatewaysError ? 'دریافت فهرست درگاه‌ها ممکن نشد.' : 'پرداخت آنلاین در حال حاضر در دسترس نیست.' }}
          </p>
          <Button class="mt-3" variant="outline" size="sm" @click="loadGateways">تلاش دوباره</Button>
        </div>
        <template v-else>
          <fieldset v-if="gateways.length > 1" class="grid gap-2" :disabled="paying || cancelling">
            <legend class="mb-1 text-sm text-muted-foreground">درگاه پرداخت</legend>
            <label v-if="hasAutomaticGateway" class="flex cursor-pointer items-center gap-2 text-sm">
              <input v-model="gateway" type="radio" name="gateway" value="" class="size-4 accent-primary">
              انتخاب خودکار
            </label>
            <label v-for="g in gateways" :key="g.code" class="flex cursor-pointer items-center gap-2 text-sm">
              <input v-model="gateway" type="radio" name="gateway" :value="g.code" class="size-4 accent-primary">
              {{ g.label }}
            </label>
          </fieldset>
          <p v-else class="text-sm text-muted-foreground">{{ gateways[0]?.label }}</p>
        </template>
        <div class="mt-4 flex flex-col gap-2 sm:flex-row">
          <Button
            v-if="!gatewaysLoading && !gatewaysError && gateways.length"
            size="lg"
            :disabled="paying || cancelling"
            @click="startPayment"
          >
            {{ paying ? 'در حال انتقال به درگاه...' : simulating ? 'اجرای شبیه‌سازی' : 'پرداخت آنلاین' }}
          </Button>
          <AlertDialogRoot>
            <AlertDialogTrigger as-child>
              <Button variant="outline" size="lg" class="text-destructive" :disabled="paying || cancelling">
                {{ cancelling ? 'در حال لغو سفارش…' : 'لغو سفارش' }}
              </Button>
            </AlertDialogTrigger>
            <AlertDialogPortal>
              <AlertDialogOverlay class="fixed inset-0 z-50 bg-black/50" />
              <AlertDialogContent
                dir="rtl"
                class="fixed top-1/2 left-1/2 z-50 w-[calc(100%-2rem)] max-w-sm -translate-x-1/2 -translate-y-1/2 rounded-xl border bg-background p-5 shadow-lg"
              >
                <AlertDialogTitle class="text-lg font-bold">سفارش لغو شود؟</AlertDialogTitle>
                <AlertDialogDescription class="mt-2 text-sm text-muted-foreground">
                  با لغو، امکان پرداخت این سفارش از بین می‌رود.
                </AlertDialogDescription>
                <div class="mt-5 flex flex-wrap justify-end gap-2">
                  <AlertDialogCancel as-child>
                    <Button variant="outline">بازگشت</Button>
                  </AlertDialogCancel>
                  <AlertDialogAction as-child>
                    <Button variant="destructive" @click="confirmCancellation">لغو سفارش</Button>
                  </AlertDialogAction>
                </div>
              </AlertDialogContent>
            </AlertDialogPortal>
          </AlertDialogRoot>
        </div>
        <p v-if="cancellationRetryTime" class="mt-3 text-sm text-muted-foreground" role="status">
          نتیجهٔ پرداخت هنوز مشخص نشده است. اگر درگاه را بدون تکمیل پرداخت بسته‌اید،
          از ساعت <bdi>{{ cancellationRetryTime }}</bdi>  دوباره لغو سفارش را امتحان کنید.
        </p>
      </section>
      <section v-else-if="order.status === 'paid'" class="rounded-xl border border-green-600/40 p-4 text-sm text-green-700 dark:text-green-400" role="status">
        پرداخت این سفارش با موفقیت انجام شده است.
      </section>
    </div>
  </div>
</template>
