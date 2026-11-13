<script setup lang="ts">
import { aboutDescription, aboutSections } from '~/content/about'

useSeoMeta({ title: 'درباره ما', description: aboutDescription })
</script>

<template>
  <ContentPage title="درباره ما" :sections="aboutSections" />
</template>
