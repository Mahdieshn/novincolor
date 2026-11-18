<script setup lang="ts">
import type { PostDetail } from '~/types/api'

const route = useRoute()
const slug = computed(() => String(route.params.slug))

const { data: post, error } = await useFetch<PostDetail>(() => `/api/posts/${encodeURIComponent(slug.value)}/`)
if (error.value?.statusCode === 404 || (!post.value && !error.value)) {
  throw createError({ statusCode: 404, statusMessage: 'مقاله پیدا نشد', fatal: true })
}

useSeoMeta({
  title: () => post.value?.seo_title,
  description: () => post.value?.seo_description,
  ogImage: () => post.value?.cover?.url,
})

const dateFormat = new Intl.DateTimeFormat('fa-IR', { dateStyle: 'long' })
</script>

<template>
  <article v-if="post" class="mx-auto max-w-3xl">
    <NuxtLink to="/blog" class="mb-4 inline-block text-sm text-muted-foreground hover:text-foreground">
      → همه مقاله‌ها
    </NuxtLink>
    <h1 class="mb-3 text-2xl font-bold leading-10">{{ post.title }}</h1>
    <div class="mb-6 flex flex-wrap items-center gap-x-3 text-sm text-muted-foreground">
      <span>{{ post.author }}</span>
      <time :datetime="post.published_at">{{ dateFormat.format(new Date(post.published_at)) }}</time>
      <NuxtLink
        v-if="post.category"
        :to="{ path: '/blog', query: { category: post.category.slug } }"
        class="hover:text-foreground"
      >
        {{ post.category.name }}
      </NuxtLink>
    </div>
    <img
      v-if="post.cover"
      :src="post.cover.url"
      :alt="post.cover.alt || post.title"
      class="mb-8 aspect-[16/9] w-full rounded-2xl object-cover"
    >
    <!-- HTML from the dashboard editor, cleaned by the server. Never use v-html for user input. -->
    <div class="post-html leading-9" v-html="post.content" />
    <div v-if="post.tags.length" class="mt-8 flex flex-wrap gap-2">
      <span v-for="tag in post.tags" :key="tag.id" class="rounded-full bg-muted px-3 py-1 text-xs text-muted-foreground">
        {{ tag.name }}
      </span>
    </div>

    <CommentSection :endpoint="`/api/posts/${encodeURIComponent(slug)}/comments/`" title="نظرات" class="mt-10" />
  </article>
</template>

<style scoped>
.post-html :deep(h2) { font-size: 1.25rem; font-weight: 700; margin-block: 1.5rem 0.5rem; }
.post-html :deep(h3) { font-size: 1.1rem; font-weight: 700; margin-block: 1.25rem 0.5rem; }
.post-html :deep(p) { margin-block: 0.75rem; }
.post-html :deep(ul) { list-style: disc; padding-inline-start: 1.5rem; margin-block: 0.75rem; }
.post-html :deep(ol) { list-style: decimal; padding-inline-start: 1.5rem; margin-block: 0.75rem; }
.post-html :deep(a) { color: var(--primary); text-decoration: underline; }
.post-html :deep(img) { max-width: 100%; height: auto; border-radius: 0.75rem; margin-block: 1rem; }
.post-html :deep(blockquote) { border-inline-start: 4px solid var(--brand-orange); padding-inline-start: 1rem; color: var(--muted-foreground); }
</style>
