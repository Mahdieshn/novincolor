<script setup lang="ts">
import { MapPin, Plus } from '@lucide/vue'
import { Button } from '@/components/ui/button'
import { Skeleton } from '@/components/ui/skeleton'
import type { Address } from '~/types/api'

useSeoMeta({ title: 'نشانی‌های من' })

const saved = useAddresses()
const dialog = ref(false)
const error = ref('')
const removing = ref<number | null>(null)

onMounted(() => { saved.load() })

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
      <Button type="button" class="gap-1.5" @click="dialog = true">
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
      <li v-for="a in saved.addresses.value" :key="a.id" class="flex flex-col gap-2 rounded-2xl border bg-card p-4">
        <p class="flex items-center gap-2 font-bold">
          <MapPin class="size-4 text-primary dark:text-brand-orange" aria-hidden="true" />
          {{ a.province_name }}، {{ a.city_name }}
        </p>
        <p class="text-sm text-muted-foreground">{{ a.address }}</p>
        <p v-if="a.postal_code" class="text-xs text-muted-foreground">کد پستی: <bdi dir="ltr">{{ a.postal_code }}</bdi></p>
        <div class="mt-auto pt-2">
          <Button
            type="button" variant="ghost" size="sm" class="text-destructive hover:text-destructive"
            :disabled="removing === a.id" :aria-label="`حذف نشانی ${a.city_name}`" @click="remove(a)"
          >
            {{ removing === a.id ? 'در حال حذف...' : 'حذف' }}
          </Button>
        </div>
      </li>
    </ul>

    <AddressDialog v-model:open="dialog" :save="saved.create" :saves="true" />
  </div>
</template>
