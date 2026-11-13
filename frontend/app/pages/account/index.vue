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
  <section class="auth-card">
    <h1>حساب کاربری</h1>
    <p>شماره موبایل: <bdi dir="ltr">{{ auth.user.value?.phone }}</bdi></p>
    <p><NuxtLink to="/account/orders">سفارش‌های من</NuxtLink></p>

    <form @submit.prevent="save">
      <label for="first_name">نام</label>
      <input id="first_name" v-model="form.first_name" type="text" autocomplete="given-name">
      <label for="last_name">نام خانوادگی</label>
      <input id="last_name" v-model="form.last_name" type="text" autocomplete="family-name">
      <label for="email">ایمیل (اختیاری)</label>
      <input id="email" v-model="form.email" type="email" dir="ltr" autocomplete="email">
      <button type="submit" :disabled="saving">ذخیره</button>
    </form>

    <p v-if="message" class="ok" role="status">{{ message }}</p>
    <p v-if="error" class="error" role="alert">{{ error }}</p>

    <button type="button" class="link" @click="logout">خروج از حساب</button>
  </section>
</template>
