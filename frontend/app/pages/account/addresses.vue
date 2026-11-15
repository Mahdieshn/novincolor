<script setup lang="ts">
import { MapPin, Pencil, Plus, Trash2 } from '@lucide/vue'
import { Button } from '@/components/ui/button'
import { Skeleton } from '@/components/ui/skeleton'
import type { Address } from '~/types/api'

useSeoMeta({ title: 'نشانی‌های من' })

const saved = useAddresses()
const dialog = ref(false)
const editing = ref<Address | null>(null)
const error = ref('')
const removing = ref<number | null>(null)

onMounted(() => { saved.load() })

function openDialog(a: Address | null) {
  editing.value = a
  dialog.value = true
}

async function remove(a: Address) {
  error.value = ''
  removing.value = a.id
  try {
    await saved.remove(a.id)
  } catch (e) {
    error.value = toApiError(e).message
  } finally {
    removing.value = null
  }
}
</script>

<template>
  <div class="grid gap-6">
    <header class="flex flex-wrap items-start justify-between gap-3">
      <div>
        <h1 class="text-2xl font-bold">نشانی‌های من</h1>
        <p class="mt-1 text-sm text-muted-foreground">هنگام ثبت سفارش فقط کافی است یکی از این نشانی‌ها را انتخاب کنید.</p>
      </div>
      <Button type="button" class="gap-1.5" @click="openDialog(null)">
        <Plus class="size-4" aria-hidden="true" />
        افزودن نشانی
      </Button>
    </header>

    <p v-if="error" class="text-sm text-destructive" role="alert">{{ error }}</p>

    <div v-if="!saved.loaded.value" class="grid gap-3 sm:grid-cols-2">
      <Skeleton v-for="n in 2" :key="n" class="h-32 rounded-2xl" />
    </div>

    <div v-else-if="!saved.addresses.value.length" class="rounded-2xl border border-dashed p-10 text-center">
      <MapPin class="mx-auto size-8 text-muted-foreground" aria-hidden="true" />
      <p class="mt-3 font-medium">هنوز نشانی‌ای ذخیره نکرده‌اید.</p>
      <p class="mt-1 text-sm text-muted-foreground">نشانی‌ها هنگام ثبت سفارش هم ذخیره می‌شوند.</p>
    </div>

    <ul v-else class="grid gap-3 sm:grid-cols-2">
      <li v-for="a in saved.addresses.value" :key="a.id" class="flex items-start gap-3 rounded-2xl border bg-card p-4">
        <span class="grid size-10 shrink-0 place-items-center rounded-full bg-primary/10 text-primary dark:text-brand-orange" aria-hidden="true">
          <MapPin class="size-5" />
        </span>
        <div class="min-w-0 grow">
          <p class="font-bold leading-10">{{ a.province_name }}، {{ a.city_name }}</p>
          <p class="text-sm leading-6 text-muted-foreground">{{ a.address }}</p>
          <p v-if="a.postal_code" class="mt-2 text-xs text-muted-foreground">کد پستی: <bdi dir="ltr">{{ a.postal_code }}</bdi></p>
        </div>
        <div class="flex shrink-0 gap-1.5">
          <Button type="button" variant="outline" size="icon" class="size-10" :aria-label="`ویرایش نشانی ${a.city_name}`" @click="openDialog(a)">
            <Pencil class="size-4" aria-hidden="true" />
          </Button>
          <Button
            type="button" variant="outline" size="icon" class="size-10 text-destructive hover:text-destructive"
            :disabled="removing === a.id" :aria-label="`حذف نشانی ${a.city_name}`" @click="remove(a)"
          >
            <Trash2 class="size-4" aria-hidden="true" />
          </Button>
        </div>
      </li>
    </ul>

    <AddressDialog
      v-model:open="dialog" :initial="editing" :saves="true"
      :save="(body) => (editing ? saved.update(editing.id, body) : saved.create(body))"
    />
  </div>
</template>
