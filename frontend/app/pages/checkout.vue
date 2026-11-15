<script setup lang="ts">
import { Pencil, Trash2 } from '@lucide/vue'
import { Button } from '@/components/ui/button'
import { Input } from '@/components/ui/input'
import { Label } from '@/components/ui/label'
import { Checkbox } from '@/components/ui/checkbox'
import { Skeleton } from '@/components/ui/skeleton'
import { Textarea } from '@/components/ui/textarea'
import type { Address, AddressInput } from '~/types/api'

useSeoMeta({ title: 'ثبت سفارش', robots: 'noindex' })

const { items, ready, clear } = useCart()
const { user } = useAuth()
const { checkout } = useOrders()
const { result, errorMessage, notices, lines, blocked, priceChanged, validate } = useCartValidation()

const { data: provinces } = await useProvinces()
const saved = useAddresses()

const form = reactive({
  first_name: '',
  last_name: '',
  phone: '',
  note: '',
})
// "Deliver to someone else": the recipient's name and phone go on the order.
const otherRecipient = ref(false)
const recipient = reactive({ first_name: '', last_name: '', phone: '' })

// Signed in: addresses live in the account (the modal saves them). Guests have no account to save
// to, so their addresses only exist on this page.
const guestAddresses = ref<Address[]>([])
const addressList = computed(() => (user.value ? saved.addresses.value : guestAddresses.value))
const selectedId = ref<number | null>(null)
const selected = computed(() => addressList.value.find((a) => a.id === selectedId.value) ?? null)
const addressDialog = ref(false)
const editing = ref<Address | null>(null)

function openAddressDialog(a: Address | null) {
  editing.value = a
  addressDialog.value = true
}

onMounted(async () => {
  if (user.value) await saved.load()
  selectedId.value ??= addressList.value[0]?.id ?? null
})

// Guests have no account, so their address is built locally from the form values.
function localAddress(id: number, body: AddressInput): Address {
  const province = provinces.value?.find((p) => p.id === body.province)
  const city = province?.cities.find((c) => c.id === body.city)
  return {
    id,
    province: body.province,
    province_name: province?.name ?? '',
    city: body.city,
    city_name: city?.name ?? '',
    address: body.address,
    postal_code: body.postal_code ?? '',
    created_at: new Date().toISOString(),
  }
}

async function saveAddress(body: AddressInput) {
  const current = editing.value
  if (user.value) {
    selectedId.value = (current ? await saved.update(current.id, body) : await saved.create(body)).id
    return
  }
  if (current) {
    guestAddresses.value = guestAddresses.value.map((g) => (g.id === current.id ? localAddress(g.id, body) : g))
    selectedId.value = current.id
    return
  }
  const local = localAddress(-Date.now(), body)
  guestAddresses.value = [local, ...guestAddresses.value]
  selectedId.value = local.id
}

async function removeAddress(a: Address) {
  try {
    if (user.value) await saved.remove(a.id)
    else guestAddresses.value = guestAddresses.value.filter((g) => g.id !== a.id)
  } catch (e) {
    serverError.value = toApiError(e).message
    return
  }
  if (selectedId.value === a.id) selectedId.value = addressList.value[0]?.id ?? null
}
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

const cannotOrder = computed(() => blocked.value || priceChanged.value)

function validateForm(): boolean {
  const e: Record<string, string> = {}
  const phone = toLatinDigits(form.phone).trim()
  if (!form.first_name.trim()) e['customer.first_name'] = 'نام را وارد کنید.'
  if (!form.last_name.trim()) e['customer.last_name'] = 'نام خانوادگی را وارد کنید.'
  if (!signedIn.value && !/^09\d{9}$/.test(phone)) e['customer.phone'] = 'شماره موبایل معتبر نیست (مثال: ۰۹۱۲۳۴۵۶۷۸۹).'
  if (!selected.value) e.shipping = 'یک نشانی انتخاب کنید یا نشانی جدید اضافه کنید.'
  if (otherRecipient.value) {
    if (!recipient.first_name.trim()) e['recipient.first_name'] = 'نام تحویل‌گیرنده را وارد کنید.'
    if (!recipient.last_name.trim()) e['recipient.last_name'] = 'نام خانوادگی تحویل‌گیرنده را وارد کنید.'
    if (!/^09\d{9}$/.test(toLatinDigits(recipient.phone).trim())) e['recipient.phone'] = 'شماره موبایل معتبر نیست (مثال: ۰۹۱۲۳۴۵۶۷۸۹).'
  }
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

  const address = selected.value!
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
        province: address.province,
        city: address.city,
        address: address.address,
        ...(address.postal_code ? { postal_code: address.postal_code } : {}),
      },
      ...(otherRecipient.value
        ? {
            recipient: {
              first_name: recipient.first_name.trim(),
              last_name: recipient.last_name.trim(),
              phone: toLatinDigits(recipient.phone).trim(),
            },
          }
        : {}),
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
// The address is one choice, so any server complaint about it shows under the list.
const shippingError = computed(() => Object.entries(fieldErrors.value).find(([k]) => k === 'shipping' || k.startsWith('shipping.'))?.[1])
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
          <h2 class="font-bold">مشخصات خریدار</h2>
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
          <div class="flex items-center justify-between gap-2">
            <h2 class="font-bold">نشانی تحویل</h2>
            <Button type="button" variant="outline" size="sm" @click="openAddressDialog(null)">+ افزودن نشانی جدید</Button>
          </div>

          <p v-if="!signedIn" class="text-xs text-muted-foreground">
            <NuxtLink to="/login?redirect=/checkout" class="underline">وارد حساب شوید</NuxtLink> تا نشانی‌هایتان ذخیره شود و دفعهٔ بعد فقط انتخابشان کنید.
          </p>

          <fieldset v-if="addressList.length" class="grid gap-2" :aria-invalid="!!shippingError">
            <legend class="sr-only">انتخاب نشانی</legend>
            <label
              v-for="a in addressList" :key="a.id"
              class="flex cursor-pointer items-start gap-3 rounded-lg border p-3 text-sm has-[:checked]:border-primary has-[:checked]:bg-primary/5"
            >
              <input v-model="selectedId" type="radio" name="address" :value="a.id" class="mt-1 accent-primary">
              <span class="min-w-0 grow">
                <span class="font-medium">{{ a.province_name }}، {{ a.city_name }}</span>
                <span class="block text-muted-foreground">{{ a.address }}</span>
                <span v-if="a.postal_code" class="block text-xs text-muted-foreground">کد پستی: <bdi dir="ltr">{{ a.postal_code }}</bdi></span>
              </span>
              <span class="flex shrink-0 gap-0.5">
                <button
                  type="button" class="rounded-md border p-1.5 text-muted-foreground hover:bg-muted hover:text-foreground"
                  :aria-label="`ویرایش نشانی ${a.city_name}`" @click.prevent="openAddressDialog(a)"
                >
                  <Pencil class="size-4" aria-hidden="true" />
                </button>
                <button
                  type="button" class="rounded-md border p-1.5 text-muted-foreground hover:bg-muted hover:text-destructive"
                  :aria-label="`حذف نشانی ${a.city_name}`" @click.prevent="removeAddress(a)"
                >
                  <Trash2 class="size-4" aria-hidden="true" />
                </button>
              </span>
            </label>
          </fieldset>
          <p v-else-if="saved.loaded.value || !signedIn" class="rounded-lg border border-dashed p-4 text-center text-sm text-muted-foreground">
            هنوز نشانی‌ای انتخاب نشده است.
          </p>
          <Skeleton v-else class="h-16 rounded-lg" />
          <p v-if="shippingError" class="text-sm text-destructive" role="alert">{{ shippingError }}</p>

          <div class="grid gap-3 border-t pt-4">
            <div class="flex items-center gap-2">
              <Checkbox id="other-recipient" v-model="otherRecipient" />
              <Label for="other-recipient">تحویل به شخص دیگر</Label>
            </div>
            <div v-if="otherRecipient" class="grid gap-4 sm:grid-cols-2">
              <div class="grid gap-2">
                <Label for="recipient_first_name">نام تحویل‌گیرنده</Label>
                <Input id="recipient_first_name" v-model="recipient.first_name" :aria-invalid="!!err('recipient.first_name')" />
                <p v-if="err('recipient.first_name')" class="text-sm text-destructive" role="alert">{{ err('recipient.first_name') }}</p>
              </div>
              <div class="grid gap-2">
                <Label for="recipient_last_name">نام خانوادگی تحویل‌گیرنده</Label>
                <Input id="recipient_last_name" v-model="recipient.last_name" :aria-invalid="!!err('recipient.last_name')" />
                <p v-if="err('recipient.last_name')" class="text-sm text-destructive" role="alert">{{ err('recipient.last_name') }}</p>
              </div>
              <div class="grid gap-2 sm:col-span-2 sm:max-w-xs">
                <Label for="recipient_phone">موبایل تحویل‌گیرنده</Label>
                <Input
                  id="recipient_phone" v-model="recipient.phone" dir="ltr" inputmode="tel" placeholder="09123456789"
                  class="text-start" :aria-invalid="!!err('recipient.phone')"
                />
                <p v-if="err('recipient.phone')" class="text-sm text-destructive" role="alert">{{ err('recipient.phone') }}</p>
              </div>
            </div>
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

    <AddressDialog v-model:open="addressDialog" :initial="editing" :save="saveAddress" :saves="signedIn" />
  </div>
</template>
