<script setup lang="ts">
import { Button } from '@/components/ui/button'
import { Input } from '@/components/ui/input'
import { Label } from '@/components/ui/label'
import { Select, SelectContent, SelectItem, SelectTrigger, SelectValue } from '@/components/ui/select'
import { Skeleton } from '@/components/ui/skeleton'
import { Textarea } from '@/components/ui/textarea'

useSeoMeta({ title: 'ثبت سفارش', robots: 'noindex' })

const { items, ready, clear } = useCart()
const { user } = useAuth()
const { checkout } = useOrders()
const { result, errorMessage, notices, lines, blocked, priceChanged, validate } = useCartValidation()

const { data: provinces } = await useProvinces()

const form = reactive({
  first_name: '',
  last_name: '',
  phone: '',
  province: '',
  city: '',
  address: '',
  postal_code: '',
  note: '',
})
const fieldErrors = ref<Record<string, string>>({})
const serverError = ref('')
const submitting = ref(false)

// Signed in: names come from the account and the phone is the account phone (the server ignores ours).
const signedIn = computed(() => !!user.value)
watch(
  user,
  (u) => {
    if (u) {
      form.first_name ||= u.first_name
      form.last_name ||= u.last_name
    }
  },
  { immediate: true },
)

const cities = computed(() => provinces.value?.find((p) => String(p.id) === form.province)?.cities ?? [])
// A city belongs to one province: changing the province clears the city.
watch(() => form.province, () => { form.city = '' })

const cannotOrder = computed(() => blocked.value || priceChanged.value)

function validateForm(): boolean {
  const e: Record<string, string> = {}
  const phone = toLatinDigits(form.phone).trim()
  const postal = toLatinDigits(form.postal_code).trim()
  if (!form.first_name.trim()) e['customer.first_name'] = 'نام را وارد کنید.'
  if (!form.last_name.trim()) e['customer.last_name'] = 'نام خانوادگی را وارد کنید.'
  if (!signedIn.value && !/^09\d{9}$/.test(phone)) e['customer.phone'] = 'شماره موبایل معتبر نیست (مثال: ۰۹۱۲۳۴۵۶۷۸۹).'
  if (!form.province) e['shipping.province'] = 'استان را انتخاب کنید.'
  if (!form.city) e['shipping.city'] = 'شهر را انتخاب کنید.'
  if (!form.address.trim()) e['shipping.address'] = 'نشانی را وارد کنید.'
  if (postal && !/^\d{10}$/.test(postal)) e['shipping.postal_code'] = 'کد پستی باید ۱۰ رقم باشد.'
  fieldErrors.value = e
  return Object.keys(e).length === 0
}

async function focusFirstError() {
  await nextTick()
  document.querySelector<HTMLElement>('[aria-invalid="true"]')?.focus()
}

async function submit() {
  if (submitting.value || cannotOrder.value) return
  serverError.value = ''
  if (!validateForm()) return focusFirstError()

  const postal = toLatinDigits(form.postal_code).trim()
  submitting.value = true
  try {
    const res = await checkout({
      // Same items as cart/validate/, including the price the shopper saw, so a stale price blocks the order.
      items: items.value.map(({ product, quantity, price }) => ({ product, quantity, price })),
      customer: {
        first_name: form.first_name.trim(),
        last_name: form.last_name.trim(),
        ...(signedIn.value ? {} : { phone: toLatinDigits(form.phone).trim() }),
      },
      shipping: {
        province: Number(form.province),
        city: Number(form.city),
        address: form.address.trim(),
        ...(postal ? { postal_code: postal } : {}),
      },
      ...(form.note.trim() ? { note: form.note.trim() } : {}),
    })
    storeOrderToken(res.order.number, res.access_token)
    clear()
    await navigateTo(`/order/${encodeURIComponent(res.order.number)}`)
  } catch (e: any) {
    const data = e?.data
    if (Array.isArray(data?.items)) {
      // Cart problems block the order; nothing was created. Show the fresh validation.
      serverError.value = 'سبد خرید شما نیاز به بررسی دارد. مشکلات را برطرف و دوباره تلاش کنید.'
      await validate()
    } else {
      const flat = flattenFieldErrors(data)
      if (Object.keys(flat).length) {
        fieldErrors.value = flat
        serverError.value = 'لطفاً خطاهای فرم را اصلاح کنید.'
        await focusFirstError()
      } else {
        serverError.value = toApiError(e).message
      }
    }
  } finally {
    submitting.value = false
  }
}

const err = (key: string) => fieldErrors.value[key]
</script>

<template>
  <div>
    <h1 class="mb-6 text-2xl font-bold">ثبت سفارش</h1>

    <div v-if="!ready" class="grid gap-3">
      <Skeleton v-for="n in 3" :key="n" class="h-20 rounded-xl" />
    </div>

    <div v-else-if="items.length === 0" class="rounded-xl border p-10 text-center">
      <p class="font-medium">سبد خرید شما خالی است.</p>
      <Button as-child class="mt-4"><NuxtLink to="/">ادامه خرید</NuxtLink></Button>
    </div>

    <form v-else class="grid gap-6 lg:grid-cols-[1fr_20rem]" novalidate @submit.prevent="submit">
      <div class="grid gap-6">
        <section class="grid gap-4 rounded-xl border p-4">
          <h2 class="font-bold">مشخصات گیرنده</h2>
          <div class="grid gap-4 sm:grid-cols-2">
            <div class="grid gap-2">
              <Label for="first_name">نام</Label>
              <Input id="first_name" v-model="form.first_name" autocomplete="given-name" :aria-invalid="!!err('customer.first_name')" />
              <p v-if="err('customer.first_name')" class="text-sm text-destructive" role="alert">{{ err('customer.first_name') }}</p>
            </div>
            <div class="grid gap-2">
              <Label for="last_name">نام خانوادگی</Label>
              <Input id="last_name" v-model="form.last_name" autocomplete="family-name" :aria-invalid="!!err('customer.last_name')" />
              <p v-if="err('customer.last_name')" class="text-sm text-destructive" role="alert">{{ err('customer.last_name') }}</p>
            </div>
          </div>
          <div v-if="!signedIn" class="grid gap-2">
            <Label for="phone">شماره موبایل</Label>
            <Input
              id="phone" v-model="form.phone" dir="ltr" inputmode="tel" autocomplete="tel" placeholder="09123456789"
              class="text-start" :aria-invalid="!!err('customer.phone')"
            />
            <p v-if="err('customer.phone')" class="text-sm text-destructive" role="alert">{{ err('customer.phone') }}</p>
            <p class="text-xs text-muted-foreground">
              برای پیگیری سفارش از این شماره استفاده می‌شود. <NuxtLink to="/login?redirect=/checkout" class="underline">ورود به حساب</NuxtLink>
            </p>
          </div>
          <p v-else class="text-sm text-muted-foreground">
            شماره موبایل: <bdi dir="ltr">{{ user?.phone }}</bdi>
          </p>
        </section>

        <section class="grid gap-4 rounded-xl border p-4">
          <h2 class="font-bold">نشانی تحویل</h2>
          <div class="grid gap-4 sm:grid-cols-2">
            <div class="grid gap-2">
              <Label for="province">استان</Label>
              <Select v-model="form.province">
                <SelectTrigger id="province" class="w-full" :aria-invalid="!!err('shipping.province')"><SelectValue placeholder="انتخاب استان" /></SelectTrigger>
                <SelectContent>
                  <SelectItem v-for="p in provinces" :key="p.id" :value="String(p.id)">{{ p.name }}</SelectItem>
                </SelectContent>
              </Select>
              <p v-if="err('shipping.province')" class="text-sm text-destructive" role="alert">{{ err('shipping.province') }}</p>
            </div>
            <div class="grid gap-2">
              <Label for="city">شهر</Label>
              <Select v-model="form.city" :disabled="!form.province">
                <SelectTrigger id="city" class="w-full" :aria-invalid="!!err('shipping.city')"><SelectValue :placeholder="form.province ? 'انتخاب شهر' : 'ابتدا استان را انتخاب کنید'" /></SelectTrigger>
                <SelectContent>
                  <SelectItem v-for="c in cities" :key="c.id" :value="String(c.id)">{{ c.name }}</SelectItem>
                </SelectContent>
              </Select>
              <p v-if="err('shipping.city')" class="text-sm text-destructive" role="alert">{{ err('shipping.city') }}</p>
            </div>
          </div>
          <div class="grid gap-2">
            <Label for="address">نشانی کامل</Label>
            <Textarea id="address" v-model="form.address" rows="3" autocomplete="street-address" :aria-invalid="!!err('shipping.address')" />
            <p v-if="err('shipping.address')" class="text-sm text-destructive" role="alert">{{ err('shipping.address') }}</p>
          </div>
          <div class="grid gap-2 sm:max-w-xs">
            <Label for="postal_code">کد پستی (اختیاری)</Label>
            <Input
              id="postal_code" v-model="form.postal_code" dir="ltr" inputmode="numeric" autocomplete="postal-code"
              maxlength="10" class="text-start" :aria-invalid="!!err('shipping.postal_code')"
            />
            <p v-if="err('shipping.postal_code')" class="text-sm text-destructive" role="alert">{{ err('shipping.postal_code') }}</p>
          </div>
          <div class="grid gap-2">
            <Label for="note">توضیحات سفارش (اختیاری)</Label>
            <Textarea id="note" v-model="form.note" rows="2" />
          </div>
        </section>
      </div>

      <aside>
        <div class="grid lg:sticky lg:top-24 gap-3 rounded-xl border p-4">
          <h2 class="font-bold">خلاصه سفارش</h2>

          <div v-if="errorMessage" class="text-sm text-destructive" role="alert">
            {{ errorMessage }}
            <Button type="button" variant="link" size="sm" class="h-auto p-0" @click="validate()">تلاش دوباره</Button>
          </div>
          <ul v-if="notices.length" class="grid gap-1 rounded-lg bg-muted/40 p-3 text-sm" role="status">
            <li v-for="(n, i) in notices" :key="i">{{ n }}</li>
          </ul>

          <ul class="grid gap-2 text-sm">
            <li v-for="{ item, line } in lines" :key="item.product" class="flex items-start justify-between gap-2">
              <Skeleton v-if="!line" class="h-5 w-full" />
              <template v-else>
                <span class="min-w-0">
                  {{ line.name ?? 'محصول حذف‌شده' }}
                  <span class="text-muted-foreground">× {{ formatNumber(item.quantity) }}</span>
                </span>
                <span v-if="line.line_total !== null" class="shrink-0">{{ formatToman(line.line_total) }}</span>
              </template>
            </li>
          </ul>

          <div class="flex items-center justify-between border-t pt-3 text-sm">
            <span class="text-muted-foreground">جمع کالاها</span>
            <Skeleton v-if="!result" class="h-5 w-24" />
            <span v-else class="font-bold">{{ formatToman(result.subtotal) }}</span>
          </div>
          <p class="text-xs text-muted-foreground">هزینه ارسال و مبلغ نهایی پس از ثبت سفارش نمایش داده می‌شود.</p>

          <p v-if="priceChanged || (blocked && result)" class="text-sm text-destructive" role="alert">
            {{ priceChanged ? 'قیمت برخی کالاها تغییر کرده است.' : 'سبد خرید مشکل دارد.' }}
            <NuxtLink to="/cart" class="underline">بازگشت به سبد خرید</NuxtLink>
          </p>
          <p v-if="serverError" class="text-sm text-destructive" role="alert">{{ serverError }}</p>

          <Button type="submit" size="lg" class="w-full" :disabled="submitting || cannotOrder">
            {{ submitting ? 'در حال ثبت...' : 'ثبت سفارش' }}
          </Button>
        </div>
      </aside>
    </form>
  </div>
</template>
