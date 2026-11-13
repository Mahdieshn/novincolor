<script setup lang="ts">
import { privacyDescription, privacySections } from '~/content/privacy'

// The old WordPress address (/سیاست-حفظ-حریم-خصوصی) redirects here: see server/middleware/legacy-redirects.ts
useSeoMeta({ title: 'سیاست حفظ حریم خصوصی', description: privacyDescription })
</script>

<template>
  <ContentPage title="سیاست حفظ حریم خصوصی" :sections="privacySections" />
</template>
