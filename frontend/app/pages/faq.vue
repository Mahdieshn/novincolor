<script setup lang="ts">
import { faqDescription, faqItems } from '~/content/faq'

useSeoMeta({ title: 'سوالات متداول', description: faqDescription })

// FAQPage structured data, built from the same list that is shown on the page.
useHead({
  script: [{
    type: 'application/ld+json',
    innerHTML: JSON.stringify({
      '@context': 'https://schema.org',
      '@type': 'FAQPage',
      mainEntity: faqItems.map((item) => ({
        '@type': 'Question',
        name: item.question,
        acceptedAnswer: { '@type': 'Answer', text: item.answer },
      })),
    }).replace(/</g, '\\u003c'),
  }],
})
</script>

<template>
  <article class="mx-auto max-w-3xl">
    <h1 class="mb-6 text-2xl font-bold">سوالات متداول</h1>
    <!-- Native <details>: keyboard accessible and works without JavaScript. -->
    <div class="grid gap-2">
      <details v-for="(item, i) in faqItems" :key="i" class="group rounded-xl border px-4 py-3 open:bg-muted/30">
        <summary class="cursor-pointer list-none font-medium leading-7 marker:hidden [&::-webkit-details-marker]:hidden">
          <span class="flex items-center justify-between gap-3">
            {{ item.question }}
            <span class="text-muted-foreground transition-transform group-open:rotate-45" aria-hidden="true">+</span>
          </span>
        </summary>
        <p class="mt-2 leading-8 text-muted-foreground">{{ item.answer }}</p>
      </details>
    </div>
    <p class="mt-8 text-sm text-muted-foreground">
      پاسخ پرسش خود را پیدا نکردید؟
      <NuxtLink to="/contact-us" class="underline">با ما تماس بگیرید.</NuxtLink>
    </p>
  </article>
</template>
