<script setup lang="ts">
import { ConfigProvider } from 'reka-ui'
import { Button } from '@/components/ui/button'
import type { NuxtError } from '#app'

// Rendered by Nuxt for any unhandled error, including the real 404s thrown by pages.
// It lives outside app.vue, so the document language and direction are set again here.
const props = defineProps<{ error: NuxtError }>()

useHead({
  htmlAttrs: { lang: 'fa', dir: 'rtl' },
  titleTemplate: (title) => (title ? `${title} | نوین‌کالر` : 'نوین‌کالر'),
})

const notFound = computed(() => props.error.statusCode === 404)
const title = computed(() => (notFound.value ? 'صفحه پیدا نشد' : 'خطایی رخ داد'))

useSeoMeta({ title, robots: 'noindex' })

// Never show raw error text or stack traces to shoppers.
const message = computed(() =>
  notFound.value
    ? 'آدرسی که وارد کرده‌اید وجود ندارد یا جابه‌جا شده است.'
    : 'متأسفانه مشکلی پیش آمد. کمی بعد دوباره تلاش کنید.',
)

const goHome = () => clearError({ redirect: '/' })
const goProducts = () => clearError({ redirect: '/products' })
</script>

<template>
  <ConfigProvider dir="rtl">
    <NuxtLayout>
      <div class="mx-auto max-w-md py-12 text-center">
        <p class="text-5xl font-bold text-muted-foreground">{{ formatNumber(error.statusCode) }}</p>
        <h1 class="mt-4 text-2xl font-bold">{{ title }}</h1>
        <p class="mt-2 text-muted-foreground">{{ message }}</p>
        <div class="mt-6 flex flex-wrap justify-center gap-2">
          <Button @click="goHome">بازگشت به صفحه اول</Button>
          <Button variant="outline" @click="goProducts">مشاهده محصولات</Button>
        </div>
      </div>
    </NuxtLayout>
  </ConfigProvider>
</template>
