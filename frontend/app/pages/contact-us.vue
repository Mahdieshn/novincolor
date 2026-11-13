<script setup lang="ts">
import { Mail, MapPin, Phone } from '@lucide/vue'

const page = await useStaticPage('contact')
const { data: contact } = await useContact()
</script>

<template>
  <article class="mx-auto max-w-3xl">
    <h1 class="mb-2 text-2xl font-bold">{{ page.title }}</h1>
    <p v-if="page.intro" class="mb-6 whitespace-pre-line leading-8 text-muted-foreground">{{ page.intro }}</p>

    <div v-if="contact" class="grid gap-4 sm:grid-cols-2">
      <section v-if="contact.phone.display || contact.mobile.display" class="grid gap-3 rounded-xl border p-4">
        <h2 class="flex items-center gap-2 font-bold"><Phone class="size-4" aria-hidden="true" /> تلفن تماس</h2>
        <ul class="grid gap-1 text-sm">
          <li v-if="contact.phone.display"><a :href="contact.phone.href" class="hover:underline"><bdi dir="ltr">{{ contact.phone.display }}</bdi></a></li>
          <li v-if="contact.mobile.display"><a :href="contact.mobile.href" class="hover:underline"><bdi dir="ltr">{{ contact.mobile.display }}</bdi></a></li>
        </ul>
      </section>

      <section v-if="contact.email" class="grid gap-3 rounded-xl border p-4">
        <h2 class="flex items-center gap-2 font-bold"><Mail class="size-4" aria-hidden="true" /> ایمیل</h2>
        <a :href="`mailto:${contact.email}`" class="text-sm hover:underline"><bdi dir="ltr">{{ contact.email }}</bdi></a>
      </section>

      <section v-if="contact.address" class="grid gap-3 rounded-xl border p-4 sm:col-span-2">
        <h2 class="flex items-center gap-2 font-bold"><MapPin class="size-4" aria-hidden="true" /> آدرس دفتر</h2>
        <address class="whitespace-pre-line text-sm not-italic leading-7">{{ contact.address }}</address>
      </section>

      <section v-if="contact.social.length" class="grid gap-3 rounded-xl border p-4 sm:col-span-2">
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
