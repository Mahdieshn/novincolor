<script setup lang="ts">
definePageMeta({ middleware: 'auth' })

const auth = useAuth()
const form = reactive({
  first_name: auth.user.value?.first_name ?? '',
  last_name: auth.user.value?.last_name ?? '',
  email: auth.user.value?.email ?? '',
})
const message = ref('')
const error = ref('')
const saving = ref(false)

async function save() {
  message.value = ''
  error.value = ''
  saving.value = true
  try {
    await auth.updateProfile(form)
    message.value = 'اطلاعات ذخیره شد.'
  } catch (e) {
    error.value = toApiError(e).message
  } finally {
    saving.value = false
  }
}

async function logout() {
  await auth.logout()
  await navigateTo('/')
}
</script>

<template>
  <div class="mx-auto grid max-w-lg gap-6">
    <h1 class="text-2xl font-bold">حساب کاربری</h1>

    <section class="flex flex-wrap items-center justify-between gap-3 rounded-xl border p-4">
      <p class="text-sm">شماره موبایل: <bdi dir="ltr" class="font-medium">{{ auth.user.value?.phone }}</bdi></p>
      <Button as-child variant="outline" size="sm"><NuxtLink to="/account/orders">سفارش‌های من</NuxtLink></Button>
    </section>

    <form class="grid gap-4 rounded-xl border p-4" @submit.prevent="save">
      <h2 class="font-bold">اطلاعات شخصی</h2>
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
        <Input id="email" v-model="form.email" type="email" dir="ltr" autocomplete="email" />
      </div>
      <div class="flex items-center gap-3">
        <Button type="submit" :disabled="saving">{{ saving ? 'در حال ذخیره...' : 'ذخیره' }}</Button>
        <p v-if="message" class="text-sm text-green-700 dark:text-green-400" role="status">{{ message }}</p>
        <p v-if="error" class="text-sm text-destructive" role="alert">{{ error }}</p>
      </div>
    </form>

    <div>
      <Button type="button" variant="outline" @click="logout">خروج از حساب</Button>
    </div>
  </div>
</template>
