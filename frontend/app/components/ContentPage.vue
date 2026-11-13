<script setup lang="ts">
import type { StaticPage } from '~/types/content'

// A static text page: one h1, an optional intro and sections of headings, paragraphs and bullet lists.
defineProps<{ page: StaticPage }>()
</script>

<template>
  <article class="mx-auto max-w-3xl">
    <h1 class="mb-6 text-2xl font-bold">{{ page.title }}</h1>
    <p v-if="page.intro" class="mb-6 whitespace-pre-line leading-8 text-muted-foreground">{{ page.intro }}</p>
    <div class="grid gap-6">
      <section v-for="(section, i) in page.sections" :key="i" class="grid gap-3">
        <h2 v-if="section.heading" class="text-lg font-bold">{{ section.heading }}</h2>
        <p v-for="(paragraph, j) in section.paragraphs" :key="j" class="whitespace-pre-line leading-8">{{ paragraph }}</p>
        <ul v-if="section.items.length" class="grid list-disc gap-2 ps-6 leading-8 marker:text-muted-foreground">
          <li v-for="(item, k) in section.items" :key="k">{{ item }}</li>
        </ul>
      </section>
    </div>
  </article>
</template>
