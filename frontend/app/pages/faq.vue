<script setup lang="ts">
const page = await useStaticPage('faq')

// FAQPage structured data, built from the same list that is shown on the page.
useHead({
  script: [{
    type: 'application/ld+json',
    innerHTML: JSON.stringify({
      '@context': 'https://schema.org',
      '@type': 'FAQPage',
      mainEntity: page.value.sections.map((item) => ({
        '@type': 'Question',
        name: item.heading,
        acceptedAnswer: { '@type': 'Answer', text: item.paragraphs.join('\n') },
      })),
    }).replace(/</g, '\\u003c'),
  }],
})
</script>

<template>
  <article class="mx-auto max-w-3xl">
    <h1 class="mb-6 text-2xl font-bold">{{ page.title }}</h1>
    <p v-if="page.intro" class="mb-6 whitespace-pre-line leading-8 text-muted-foreground">{{ page.intro }}</p>
    <!-- Native <details>: keyboard accessible and works without JavaScript. -->
    <div class="grid gap-2">
      <details v-for="(item, i) in page.sections" :key="i" class="group rounded-xl border px-4 py-3 open:bg-muted/30">
        <summary class="cursor-pointer list-none font-medium leading-7 marker:hidden [&::-webkit-details-marker]:hidden">
          <span class="flex items-center justify-between gap-3">
            {{ item.heading }}
            <span class="text-muted-foreground transition-transform group-open:rotate-45" aria-hidden="true">+</span>
          </span>
        </summary>
        <p v-for="(paragraph, j) in item.paragraphs" :key="j" class="mt-2 whitespace-pre-line leading-8 text-muted-foreground">{{ paragraph }}</p>
      </details>
    </div>
    <p class="mt-8 text-sm text-muted-foreground">
      پاسخ پرسش خود را پیدا نکردید؟
      <NuxtLink to="/contact-us" class="underline">با ما تماس بگیرید.</NuxtLink>
    </p>
  </article>
</template>
