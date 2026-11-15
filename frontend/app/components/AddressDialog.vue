<script setup lang="ts">
import { Button } from '@/components/ui/button'
import { Input } from '@/components/ui/input'
import { Label } from '@/components/ui/label'
import { Select, SelectContent, SelectItem, SelectTrigger, SelectValue } from '@/components/ui/select'
import { Sheet, SheetContent, SheetDescription, SheetFooter, SheetHeader, SheetTitle } from '@/components/ui/sheet'
import { Textarea } from '@/components/ui/textarea'
import type { Address, AddressInput } from '~/types/api'

// A modal form for one delivery address. The parent decides what "save" means (the API for a signed-in
// customer, local state for a guest); an error thrown by `save` is shown under the matching field.
const props = defineProps<{ save: (body: AddressInput) => Promise<unknown>; saves: boolean; initial?: Address | null }>()
const open = defineModel<boolean>('open', { required: true })

const { data: provinces } = await useProvinces()

const empty = () => ({ province: '', city: '', address: '', postal_code: '' })
const form = reactive(empty())
const errors = ref<Record<string, string>>({})
const submitError = ref('')
const submitting = ref(false)

const cities = computed(() => provinces.value?.find((p) => String(p.id) === form.province)?.cities ?? [])
watch(() => form.province, () => { form.city = '' })

// A fresh form every time the modal opens; when editing, it starts from the saved address.
watch(open, async (isOpen) => {
  if (!isOpen) return
  Object.assign(form, empty())
  errors.value = {}
  submitError.value = ''
  const a = props.initial
  if (a) {
    form.province = String(a.province)
    await nextTick() // the province watcher clears the city, so set it afterwards
    form.city = String(a.city)
    form.address = a.address
    form.postal_code = a.postal_code ?? ''
  }
})

function validate() {
  const e: Record<string, string> = {}
  const postal = toLatinDigits(form.postal_code).trim()
  if (!form.province) e.province = 'استان را انتخاب کنید.'
  if (!form.city) e.city = 'شهر را انتخاب کنید.'
  if (!form.address.trim()) e.address = 'نشانی را وارد کنید.'
  if (postal && !/^\d{10}$/.test(postal)) e.postal_code = 'کد پستی باید ۱۰ رقم باشد.'
  errors.value = e
  return Object.keys(e).length === 0
}

async function submit() {
  submitError.value = ''
  if (!validate()) {
    await nextTick()
    document.querySelector<HTMLElement>('[data-address-dialog] [aria-invalid="true"]')?.focus()
    return
  }
  const postal = toLatinDigits(form.postal_code).trim()
  submitting.value = true
  try {
    await props.save({
      province: Number(form.province),
      city: Number(form.city),
      address: form.address.trim(),
      // When editing, an empty value must be sent so a removed postal code is actually cleared.
      ...(postal || props.initial ? { postal_code: postal } : {}),
    })
    open.value = false
  } catch (e: any) {
    const { detail, ...fields } = flattenFieldErrors(e?.data)
    errors.value = fields
    submitError.value = detail ?? (Object.keys(fields).length ? '' : toApiError(e).message)
  } finally {
    submitting.value = false
  }
}
</script>

<template>
  <Sheet v-model:open="open">
    <SheetContent
      side="bottom"
      data-address-dialog
      class="max-h-[92dvh] overflow-y-auto rounded-t-2xl pb-[calc(env(safe-area-inset-bottom)+1rem)] sm:inset-auto sm:left-1/2 sm:top-1/2 sm:w-[calc(100%-2rem)] sm:max-w-lg sm:-translate-x-1/2 sm:-translate-y-1/2 sm:rounded-xl sm:border sm:pb-0"
    >
      <SheetHeader>
        <SheetTitle class="ps-8">{{ props.initial ? 'ویرایش نشانی' : 'افزودن نشانی جدید' }}</SheetTitle>
        <SheetDescription>
          {{ props.saves
            ? 'این نشانی در حساب شما ذخیره می‌شود و دفعهٔ بعد فقط کافی است آن را انتخاب کنید.'
            : 'برای ذخیرهٔ نشانی‌ها وارد حساب خود شوید؛ این نشانی فقط برای همین سفارش استفاده می‌شود.' }}
        </SheetDescription>
      </SheetHeader>

      <form class="grid gap-4 px-4" novalidate @submit.prevent="submit">
        <div class="grid gap-4 sm:grid-cols-2">
          <div class="grid gap-2">
            <Label for="addr-province">استان</Label>
            <Select v-model="form.province">
              <SelectTrigger id="addr-province" class="w-full" :aria-invalid="!!errors.province"><SelectValue placeholder="انتخاب استان" /></SelectTrigger>
              <SelectContent>
                <SelectItem v-for="p in provinces" :key="p.id" :value="String(p.id)">{{ p.name }}</SelectItem>
              </SelectContent>
            </Select>
            <p v-if="errors.province" class="text-sm text-destructive" role="alert">{{ errors.province }}</p>
          </div>
          <div class="grid gap-2">
            <Label for="addr-city">شهر</Label>
            <Select v-model="form.city" :disabled="!form.province">
              <SelectTrigger id="addr-city" class="w-full" :aria-invalid="!!errors.city"><SelectValue :placeholder="form.province ? 'انتخاب شهر' : 'ابتدا استان را انتخاب کنید'" /></SelectTrigger>
              <SelectContent>
                <SelectItem v-for="c in cities" :key="c.id" :value="String(c.id)">{{ c.name }}</SelectItem>
              </SelectContent>
            </Select>
            <p v-if="errors.city" class="text-sm text-destructive" role="alert">{{ errors.city }}</p>
          </div>
        </div>
        <div class="grid gap-2">
          <Label for="addr-address">نشانی کامل</Label>
          <Textarea id="addr-address" v-model="form.address" rows="3" autocomplete="street-address" :aria-invalid="!!errors.address" />
          <p v-if="errors.address" class="text-sm text-destructive" role="alert">{{ errors.address }}</p>
        </div>
        <div class="grid gap-2 sm:max-w-xs">
          <Label for="addr-postal">کد پستی (اختیاری)</Label>
          <Input
            id="addr-postal" v-model="form.postal_code" dir="ltr" inputmode="numeric" autocomplete="postal-code"
            maxlength="10" class="text-start" :aria-invalid="!!errors.postal_code"
          />
          <p v-if="errors.postal_code" class="text-sm text-destructive" role="alert">{{ errors.postal_code }}</p>
        </div>
        <p v-if="submitError" class="text-sm text-destructive" role="alert">{{ submitError }}</p>

        <SheetFooter class="px-0 sm:flex-row sm:justify-end">
          <Button type="button" variant="outline" :disabled="submitting" @click="open = false">انصراف</Button>
          <Button type="submit" :disabled="submitting">{{ submitting ? 'در حال ذخیره...' : props.initial ? 'ذخیره تغییرات' : props.saves ? 'ذخیره و انتخاب' : 'تأیید نشانی' }}</Button>
        </SheetFooter>
      </form>
    </SheetContent>
  </Sheet>
</template>
