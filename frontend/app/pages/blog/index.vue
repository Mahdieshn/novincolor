<script setup lang="ts">
import type { Paginated, PostCategory, PostListItem } from '~/types/api'

useSeoMeta({
  title: 'وبلاگ',
  description: 'مقاله‌ها و راهنمای نگهداری، شست‌وشو و مراقبت از رنگ خودرو در وبلاگ نوین‌کالر.',
})

const route = useRoute()
const page = computed(() => Math.max(1, Number(route.query.page) || 1))
const category = computed(() => (typeof route.query.category === 'string' ? route.query.category : ''))

const { data: categories } = await useFetch<PostCategory[]>('/api/post-categories/', { key: 'blog:categories' })
const { data, error } = await useFetch<Paginated<PostListItem>>('/api/posts/', {
  query: computed(() => ({ page: page.value, category: category.value || undefined })),
})
if (error.value?.statusCode === 404 && page.value > 1) {
  throw createError({ statusCode: 404, statusMessage: 'صفحه پیدا نشد', fatal: true })
}

const dateFormat = new Intl.DateTimeFormat('fa-IR', { dateStyle: 'long' })
const hasNext = computed(() => !!data.value?.next)
</script>

<template>
  <section class="mx-auto max-w-5xl">
    <h1 class="mb-6 text-2xl font-bold">وبلاگ</h1>

    <div v-if="categories?.length" class="mb-6 flex flex-wrap gap-2">
      <NuxtLink
        to="/blog"
        class="rounded-full border px-4 py-1.5 text-sm hover:bg-accent"
        :class="!category && 'border-brand-orange bg-accent font-bold'"
      >
        همه
      </NuxtLink>
      <NuxtLink
        v-for="c in categories"
        :key="c.id"
        :to="{ path: '/blog', query: { category: c.slug } }"
        class="rounded-full border px-4 py-1.5 text-sm hover:bg-accent"
        :class="category === c.slug && 'border-brand-orange bg-accent font-bold'"
      >
        {{ c.name }}
      </NuxtLink>
    </div>

    <p v-if="error && error.statusCode !== 404" class="text-destructive">
      دریافت مقاله‌ها با خطا روبه‌رو شد. دوباره تلاش کنید.
    </p>
    <p v-else-if="!data?.results.length" class="text-muted-foreground">هنوز مقاله‌ای منتشر نشده است.</p>

    <div v-else class="grid gap-4 sm:grid-cols-2 lg:grid-cols-3">
      <NuxtLink
        v-for="post in data.results"
        :key="post.id"
        :to="`/blog/${post.slug}`"
        class="group grid content-start overflow-hidden rounded-2xl border bg-card transition hover:border-brand-orange hover:shadow-md"
      >
        <img
          v-if="post.cover"
          :src="post.cover.url"
          :alt="post.cover.alt || post.title"
          loading="lazy"
          class="aspect-[16/9] w-full object-cover"
        >
        <div class="grid gap-3 p-5">
          <div class="flex items-center gap-2 text-xs text-muted-foreground">
            <span v-if="post.category">{{ post.category.name }} ·</span>
            <time :datetime="post.published_at">{{ dateFormat.format(new Date(post.published_at)) }}</time>
          </div>
          <h2 class="text-lg font-bold leading-8 group-hover:text-primary">{{ post.title }}</h2>
          <p v-if="post.excerpt" class="line-clamp-3 text-sm leading-7 text-muted-foreground">{{ post.excerpt }}</p>
          <span class="text-sm font-medium text-primary">ادامه مطلب ←</span>
        </div>
      </NuxtLink>
    </div>

    <nav v-if="page > 1 || hasNext" class="mt-8 flex items-center justify-between" aria-label="صفحه‌بندی">
      <NuxtLink
        v-if="hasNext"
        :to="{ path: '/blog', query: { category: category || undefined, page: page + 1 } }"
        class="rounded-full border px-4 py-2 text-sm hover:bg-accent"
      >
        مقاله‌های قدیمی‌تر
      </NuxtLink>
      <span v-else />
      <NuxtLink
        v-if="page > 1"
        :to="{ path: '/blog', query: { category: category || undefined, page: page > 2 ? page - 1 : undefined } }"
        class="rounded-full border px-4 py-2 text-sm hover:bg-accent"
      >
        مقاله‌های جدیدتر
      </NuxtLink>
    </nav>
  </section>
</template>
