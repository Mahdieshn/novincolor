<script setup lang="ts">
const route = useRoute()
const q = computed(() => (typeof route.query.q === 'string' ? route.query.q.trim() : ''))
const exact = computed(() => route.query.exact === '1')

useSeoMeta({
  title: () => (q.value ? `جستجوی ${q.value}` : 'جستجو'),
  robots: 'noindex',
})
</script>

<template>
  <div>
    <ProductListing v-if="q" :title="`نتایج جستجو برای «${q}»`" :q="q" :exact="exact" />
    <template v-else>
      <h1 class="mb-6 text-2xl font-bold">جستجو</h1>
      <p class="text-muted-foreground">عبارت مورد نظر را در کادر جستجوی بالای صفحه وارد کنید.</p>
    </template>
  </div>
</template>
