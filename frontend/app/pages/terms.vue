<script setup lang="ts">
import { termsDescription, termsSections } from '~/content/terms'

useSeoMeta({ title: 'قوانین فروشگاه', description: termsDescription })
</script>

<template>
  <ContentPage title="قوانین و مقررات" :sections="termsSections" />
</template>
