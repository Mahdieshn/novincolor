<script setup lang="ts">
import { Send } from '@lucide/vue'
import { Button } from '@/components/ui/button'
import { Textarea } from '@/components/ui/textarea'

const MAX_LENGTH = 2000

const props = defineProps<{ endpoint: string; parent?: number; placeholder?: string; autofocus?: boolean }>()
const emit = defineEmits<{ (e: 'sent'): void; (e: 'cancel'): void }>()

const { user } = useAuth()
const { api } = useApi()
const toast = useToast()
const route = useRoute()

const body = ref('')
const error = ref('')
const loading = ref(false)
const field = useTemplateRef<InstanceType<typeof Textarea>>('field')
const fieldId = computed(() => `comment-body-${props.parent ?? 'new'}`)

onMounted(() => { if (props.autofocus) field.value?.$el.focus() })

async function submit() {
  const text = body.value.trim()
  if (!text) {
    error.value = 'متن نظر را بنویسید.'
    return
  }
  error.value = ''
  loading.value = true
  try {
    const result = await api<{ detail: string }>(props.endpoint, {
      method: 'POST',
      body: { body: text, ...(props.parent ? { parent: props.parent } : {}) },
    })
    body.value = ''
    toast.success(result.detail)
    emit('sent')
  } catch (e: any) {
    const code = e?.statusCode ?? e?.status
    if (code === 429) {
      error.value = 'تعداد نظرهای شما زیاد بود. کمی بعد دوباره تلاش کنید.'
    } else if (code === 401 || code === 403) {
      user.value = null // the session expired: show the login prompt instead
    } else {
      error.value = toApiError(e).message
    }
  } finally {
    loading.value = false
  }
}
</script>

<template>
  <p v-if="!user" class="rounded-xl border bg-muted/40 p-4 text-center text-sm text-muted-foreground">
    برای ثبت نظر
    <NuxtLink :to="{ path: '/login', query: { redirect: route.fullPath } }" class="font-semibold text-primary underline underline-offset-4">
      وارد شوید
    </NuxtLink>.
  </p>

  <form v-else class="grid gap-3" novalidate @submit.prevent="submit">
    <label class="sr-only" :for="fieldId">متن نظر</label>
    <Textarea
      :id="fieldId"
      ref="field"
      v-model="body"
      :maxlength="MAX_LENGTH"
      :placeholder="placeholder ?? 'نظر خود را بنویسید…'"
      :aria-invalid="!!error"
      :aria-describedby="error ? `${fieldId}-error` : undefined"
      class="min-h-24"
      :disabled="loading"
    />
    <p v-if="error" :id="`${fieldId}-error`" class="text-sm text-destructive" role="alert">{{ error }}</p>
    <div class="flex items-center justify-between gap-3">
      <p class="text-xs text-muted-foreground">نظر شما پس از تأیید نمایش داده می‌شود.</p>
      <div class="flex gap-2">
        <Button v-if="parent" type="button" variant="ghost" size="sm" class="cursor-pointer" @click="emit('cancel')">انصراف</Button>
        <Button type="submit" size="sm" class="cursor-pointer" :disabled="loading">
          <Send aria-hidden="true" class="rtl:-scale-x-100" />
          {{ loading ? 'در حال ارسال…' : 'ارسال' }}
        </Button>
      </div>
    </div>
  </form>
</template>
