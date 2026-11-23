<script setup lang="ts">
import { NuxtLink } from '#components'
import type { HomeItem, HomeSection } from '~/types/homepage'
import { getHomeBannerMobile } from '~/utils/homeBanner'
defineProps<{ section: HomeSection }>()

function bannerAlt(item: HomeItem) {
  return [item.title.replace(/\s+/g, ' '), item.link_label, item.image_alt].filter(Boolean).join('؛ ')
}
</script>

<template>
  <section :aria-label="section.title" class="grid gap-5 md:grid-cols-2">
    <h2 class="sr-only">{{ section.title }}</h2>
    <component :is="item.link_url ? NuxtLink : 'div'" v-for="(item, index) in section.items" :key="item.id" :to="item.link_url || undefined" class="collection" :class="index % 2 === 0 ? 'dark-collection' : 'light-collection'">
      <picture v-if="item.image">
        <source v-if="getHomeBannerMobile(item.image)" media="(max-width: 767px)" :srcset="getHomeBannerMobile(item.image)">
        <img :src="item.image" :alt="bannerAlt(item)" width="1228" height="700" loading="lazy" decoding="async">
      </picture>
      <span v-else class="collection-placeholder">{{ item.title }}</span>
    </component>
  </section>
</template>

<style scoped>
.collection { display: block; overflow: hidden; border-radius: 1.75rem; }
.collection img { display: block; width: 100%; height: auto; }
.dark-collection { background: #260b0e; color: #fff; }
.light-collection { background: #efdfca; color: #3c2116; }
.collection-placeholder { display: grid; place-items: center; min-height: 200px; padding: 2rem; white-space: pre-line; }
.collection:focus-visible { outline: 2px solid var(--ring); outline-offset: 4px; }
</style>
