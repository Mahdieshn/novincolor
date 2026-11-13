<script setup lang="ts">
import type { ContentSection } from '~/types/content'

// A static text page: one h1 and sections of headings, paragraphs and bullet lists.
defineProps<{ title: string; sections: ContentSection[] }>()
</script>

<template>
  <article class="mx-auto max-w-3xl">
    <h1 class="mb-6 text-2xl font-bold">{{ title }}</h1>
    <div class="grid gap-6">
      <section v-for="(section, i) in sections" :key="i" class="grid gap-3">
        <h2 v-if="section.heading" class="text-lg font-bold">{{ section.heading }}</h2>
        <p v-for="(paragraph, j) in section.paragraphs" :key="j" class="leading-8">{{ paragraph }}</p>
        <ul v-if="section.items?.length" class="grid list-disc gap-2 ps-6 leading-8 marker:text-muted-foreground">
          <li v-for="(item, k) in section.items" :key="k">{{ item }}</li>
        </ul>
      </section>
    </div>
  </article>
</template>
