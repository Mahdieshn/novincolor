<script setup lang="ts">
const auth = useAuth()
const route = useRoute()

// Already signed in: nothing to do here.
if (auth.user.value) {
  await navigateTo('/account')
}

const step = ref<'phone' | 'code'>('phone')
const phone = ref('')
const code = ref('')
const error = ref('')
const loading = ref(false)
const cooldown = ref(0)
let timer: ReturnType<typeof setInterval> | undefined

function startCooldown(seconds: number) {
  cooldown.value = seconds
  clearInterval(timer)
  timer = setInterval(() => {
    cooldown.value -= 1
    if (cooldown.value <= 0) clearInterval(timer)
  }, 1000)
}

onBeforeUnmount(() => clearInterval(timer))

// Only follow redirects that stay on this site.
function safeRedirect() {
  const target = String(route.query.redirect ?? '')
  return target.startsWith('/') && !target.startsWith('//') ? target : '/account'
}

async function sendCode() {
  error.value = ''
  loading.value = true
  try {
    const { cooldown: seconds } = await auth.requestOtp(phone.value)
    step.value = 'code'
    code.value = ''
    startCooldown(seconds)
  } catch (e) {
    const failure = toApiError(e)
    error.value = failure.message
    if (failure.retryAfter) startCooldown(failure.retryAfter)
  } finally {
    loading.value = false
  }
}

async function verify() {
  error.value = ''
  loading.value = true
  try {
    await auth.verifyOtp(phone.value, code.value)
    await navigateTo(safeRedirect())
  } catch (e) {
    error.value = toApiError(e).message
  } finally {
    loading.value = false
  }
}

function editPhone() {
  step.value = 'phone'
  error.value = ''
}
</script>

<template>
  <section class="auth-card">
    <h1>ورود / ثبت‌نام</h1>

    <form v-if="step === 'phone'" @submit.prevent="sendCode">
      <label for="phone">شماره موبایل</label>
      <input
        id="phone"
        v-model="phone"
        type="tel"
        inputmode="tel"
        autocomplete="tel"
        dir="ltr"
        placeholder="09123456789"
        required
        autofocus
      >
      <button type="submit" :disabled="loading || (cooldown > 0 && !!error)">
        {{ cooldown > 0 && error ? `تلاش مجدد پس از ${cooldown} ثانیه` : 'دریافت کد' }}
      </button>
    </form>

    <form v-else @submit.prevent="verify">
      <p>کد ارسال‌شده به <bdi dir="ltr">{{ phone }}</bdi> را وارد کنید.</p>
      <label for="code">کد تأیید</label>
      <input
        id="code"
        v-model="code"
        type="text"
        inputmode="numeric"
        autocomplete="one-time-code"
        dir="ltr"
        maxlength="10"
        required
        autofocus
      >
      <button type="submit" :disabled="loading">ورود</button>
      <div class="row">
        <button type="button" class="link" @click="editPhone">ویرایش شماره</button>
        <button type="button" class="link" :disabled="loading || cooldown > 0" @click="sendCode">
          {{ cooldown > 0 ? `ارسال مجدد (${cooldown})` : 'ارسال مجدد کد' }}
        </button>
      </div>
    </form>

    <p v-if="error" class="error" role="alert">{{ error }}</p>
  </section>
</template>
