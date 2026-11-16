<script setup lang="ts">
import type { HomeSection } from '~/types/homepage'
import { ArrowLeft, BookOpen } from '@lucide/vue'
import type { PostListItem } from '~/types/api'
defineProps<{ posts: PostListItem[]; section: HomeSection }>()
</script>
<template>
  <section aria-labelledby="journal-title">
    <div class="mb-7 flex flex-wrap items-end justify-between gap-4"><div><p class="text-xs font-bold tracking-wider text-[#ad5a32]">{{ section.eyebrow }}</p><h2 id="journal-title" class="mt-3 font-display text-2xl font-bold sm:text-3xl">{{ section.title }}</h2><p class="mt-2 text-sm text-muted-foreground">{{ section.description }}</p></div><NuxtLink v-if="section.link_label && section.link_url" :to="section.link_url" class="inline-flex items-center gap-2 text-sm font-bold text-primary">{{ section.link_label }} <ArrowLeft class="size-4" /></NuxtLink></div>
    <div class="grid gap-4 md:grid-cols-3"><NuxtLink v-for="post in posts" :key="post.id" :to="`/blog/${encodeURIComponent(post.slug)}`" class="journal-card group overflow-hidden rounded-[1.6rem] border bg-card"><div class="relative aspect-[16/9] overflow-hidden bg-muted"><img v-if="post.cover" :src="post.cover.url" :alt="post.cover.alt || post.title" loading="lazy" class="size-full object-cover transition duration-500 group-hover:scale-105"><div v-else class="journal-placeholder flex size-full items-center justify-center"><BookOpen class="size-10 text-white/60" /></div><span class="absolute bottom-3 right-3 rounded-full border border-white/40 bg-white/70 px-3 py-1 text-xs text-[#50170e] backdrop-blur-xl">{{ post.category?.name || 'مجله نوین‌کالر' }}</span></div><div class="p-5"><h3 class="font-display font-bold leading-8">{{ post.title }}</h3><p v-if="post.excerpt" class="mt-2 line-clamp-2 text-sm leading-7 text-muted-foreground">{{ post.excerpt }}</p><span class="mt-4 inline-flex items-center gap-2 text-xs font-bold text-primary">خواندن مقاله <ArrowLeft class="size-4" /></span></div></NuxtLink></div>
  </section>
</template>
<style scoped>
.journal-card { transition: transform .25s, box-shadow .25s; }.journal-card:hover { transform: translateY(-4px); box-shadow: 0 18px 35px #541e1018; }.journal-placeholder { background: radial-gradient(circle at 30% 30%, #cf8150, #631e1b); }
</style>
