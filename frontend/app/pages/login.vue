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
  <div class="mx-auto max-w-sm rounded-xl border p-6">
    <h1 class="mb-1 text-xl font-bold">ورود / ثبت‌نام</h1>
    <p class="mb-5 text-sm text-muted-foreground">
      برای ورود یا ساخت حساب، شماره موبایل خود را وارد کنید تا کد تأیید برایتان ارسال شود.
    </p>

    <form v-if="step === 'phone'" class="grid gap-4" @submit.prevent="sendCode">
      <div class="grid gap-2">
        <Label for="phone">شماره موبایل</Label>
        <Input
          id="phone"
          v-model="phone"
          type="tel"
          inputmode="tel"
          autocomplete="tel"
          dir="ltr"
          placeholder="09123456789"
          required
          autofocus
        />
      </div>
      <Button type="submit" size="lg" :disabled="loading || (cooldown > 0 && !!error)">
        {{ cooldown > 0 && error ? `تلاش مجدد پس از ${formatNumber(cooldown)} ثانیه` : 'دریافت کد' }}
      </Button>
    </form>

    <form v-else class="grid gap-4" @submit.prevent="verify">
      <p class="text-sm">کد ارسال‌شده به <bdi dir="ltr">{{ phone }}</bdi> را وارد کنید.</p>
      <div class="grid gap-2">
        <Label for="code">کد تأیید</Label>
        <Input
          id="code"
          v-model="code"
          type="text"
          inputmode="numeric"
          autocomplete="one-time-code"
          dir="ltr"
          maxlength="10"
          required
          autofocus
        />
      </div>
      <Button type="submit" size="lg" :disabled="loading">ورود</Button>
      <div class="flex items-center justify-between">
        <Button type="button" variant="link" size="sm" class="h-auto p-0" @click="editPhone">ویرایش شماره</Button>
        <Button type="button" variant="link" size="sm" class="h-auto p-0" :disabled="loading || cooldown > 0" @click="sendCode">
          {{ cooldown > 0 ? `ارسال مجدد (${formatNumber(cooldown)})` : 'ارسال مجدد کد' }}
        </Button>
      </div>
    </form>

    <p v-if="error" class="mt-4 text-sm text-destructive" role="alert">{{ error }}</p>
  </div>
</template>
