<script setup lang="ts">
import { Mail, MapPin, Phone } from '@lucide/vue'
import { contact } from '~/content/site'

useSeoMeta({
  title: 'تماس با ما',
  description: 'راه‌های ارتباط با نوین‌کالر: تلفن، ایمیل، نشانی دفتر و شبکه‌های اجتماعی.',
})
</script>

<template>
  <article class="mx-auto max-w-3xl">
    <h1 class="mb-2 text-2xl font-bold">تماس با ما</h1>
    <p class="mb-6 leading-8 text-muted-foreground">
      در تمام روزهای هفته می‌توانید برای بیان مشکلات یا پرسش‌های خود با ما تماس بگیرید. همچنین می‌توانید به دفتر ما مراجعه کنید و ضمن بیان مشکل خود، از مزایای خرید حضوری هم بهره‌مند شوید.
    </p>

    <div class="grid gap-4 sm:grid-cols-2">
      <section class="grid gap-3 rounded-xl border p-4">
        <h2 class="flex items-center gap-2 font-bold"><Phone class="size-4" aria-hidden="true" /> تلفن تماس</h2>
        <ul class="grid gap-1 text-sm">
          <li><a :href="contact.phone.href" class="hover:underline"><bdi dir="ltr">{{ contact.phone.display }}</bdi></a></li>
          <li><a :href="contact.mobile.href" class="hover:underline"><bdi dir="ltr">{{ contact.mobile.display }}</bdi></a></li>
        </ul>
      </section>

      <section class="grid gap-3 rounded-xl border p-4">
        <h2 class="flex items-center gap-2 font-bold"><Mail class="size-4" aria-hidden="true" /> ایمیل</h2>
        <a :href="`mailto:${contact.email}`" class="text-sm hover:underline"><bdi dir="ltr">{{ contact.email }}</bdi></a>
      </section>

      <section class="grid gap-3 rounded-xl border p-4 sm:col-span-2">
        <h2 class="flex items-center gap-2 font-bold"><MapPin class="size-4" aria-hidden="true" /> آدرس دفتر</h2>
        <address class="text-sm not-italic leading-7">{{ contact.address }}</address>
      </section>

      <section class="grid gap-3 rounded-xl border p-4 sm:col-span-2">
        <h2 class="font-bold">شبکه‌های اجتماعی</h2>
        <ul class="flex flex-wrap gap-x-6 gap-y-2 text-sm">
          <li v-for="s in contact.social" :key="s.label">
            <a :href="s.href" target="_blank" rel="noopener noreferrer" class="hover:underline">
              {{ s.label }}: <bdi dir="ltr">{{ s.handle }}</bdi>
            </a>
          </li>
        </ul>
      </section>
    </div>
  </article>
</template>
