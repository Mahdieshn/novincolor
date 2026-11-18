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
    <h1 class="mb-6 text-2xl font-bold">
      <template v-if="q">نتایج جستجو برای «{{ q }}»</template>
      <template v-else>جستجو</template>
    </h1>
    <p v-if="!q" class="text-muted-foreground">عبارت مورد نظر را در کادر جستجوی بالای صفحه وارد کنید.</p>
    <ProductListing v-else :q="q" :exact="exact" />
  </div>
</template>
