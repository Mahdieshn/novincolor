<script setup lang="ts">
import { Button } from '@/components/ui/button'
import { Input } from '@/components/ui/input'
import { Label } from '@/components/ui/label'

useSeoMeta({ title: 'نمایهٔ من' })

const auth = useAuth()
const form = reactive({
  first_name: auth.user.value?.first_name ?? '',
  last_name: auth.user.value?.last_name ?? '',
  email: auth.user.value?.email ?? '',
})
const toast = useToast()
const saving = ref(false)

async function save() {
  saving.value = true
  try {
    await auth.updateProfile(form)
    toast.success('اطلاعات ذخیره شد.')
  } catch (e) {
    toast.error(toApiError(e).message)
  } finally {
    saving.value = false
  }
}
</script>

<template>
  <div class="grid gap-6">
    <header>
      <h1 class="text-2xl font-bold">نمایهٔ من</h1>
      <p class="mt-1 text-sm text-muted-foreground">این اطلاعات هنگام ثبت سفارش به‌صورت خودکار پر می‌شود.</p>
    </header>

    <form class="grid max-w-2xl gap-4 rounded-2xl border bg-card p-4 sm:p-5" @submit.prevent="save">
      <div class="grid gap-2">
        <Label>شماره موبایل</Label>
        <p class="flex h-9 items-center rounded-md border bg-muted/50 px-3 text-sm text-muted-foreground">
          <bdi dir="ltr">{{ auth.user.value?.phone }}</bdi>
        </p>
        <p class="text-xs text-muted-foreground">شماره موبایل شما ورود به حساب را تأیید می‌کند و قابل تغییر نیست.</p>
      </div>
      <div class="grid gap-4 sm:grid-cols-2">
        <div class="grid gap-2">
          <Label for="first_name">نام</Label>
          <Input id="first_name" v-model="form.first_name" type="text" autocomplete="given-name" />
        </div>
        <div class="grid gap-2">
          <Label for="last_name">نام خانوادگی</Label>
          <Input id="last_name" v-model="form.last_name" type="text" autocomplete="family-name" />
        </div>
      </div>
      <div class="grid gap-2">
        <Label for="email">ایمیل (اختیاری)</Label>
        <Input id="email" v-model="form.email" type="email" dir="ltr" autocomplete="email" class="text-start" />
      </div>
      <div class="flex flex-wrap items-center gap-3">
        <Button type="submit" :disabled="saving">{{ saving ? 'در حال ذخیره...' : 'ذخیره تغییرات' }}</Button>
      </div>
    </form>
  </div>
</template>
