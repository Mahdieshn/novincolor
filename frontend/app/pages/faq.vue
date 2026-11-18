<script setup lang="ts">
const page = await useStaticPage('faq')
const openIndex = ref<number | null>(null)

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
    <div class="grid gap-2">
      <div v-for="(item, i) in page.sections" :key="i" class="rounded-xl border px-4 transition-colors" :class="{ 'bg-muted/30': openIndex === i }">
        <button type="button" class="flex w-full cursor-pointer items-center justify-between gap-3 py-3 text-start font-medium leading-7" :aria-expanded="openIndex === i" :aria-controls="`faq-item-${i}`" @click="openIndex = openIndex === i ? null : i">
          {{ item.heading }}
          <span class="text-muted-foreground transition-transform duration-300" :class="{ 'rotate-45': openIndex === i }" aria-hidden="true">+</span>
        </button>
        <Collapse :id="`faq-item-${i}`" :open="openIndex === i">
          <div class="pb-3">
            <p v-for="(paragraph, j) in item.paragraphs" :key="j" class="whitespace-pre-line leading-8 text-muted-foreground" :class="{ 'mt-2': j > 0 }">{{ paragraph }}</p>
          </div>
        </Collapse>
      </div>
    </div>
    <p class="mt-8 text-sm text-muted-foreground">
      پاسخ پرسش خود را پیدا نکردید؟
      <NuxtLink to="/contact-us" class="underline">با ما تماس بگیرید.</NuxtLink>
    </p>
  </article>
</template>
