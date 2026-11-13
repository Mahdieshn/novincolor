<script setup lang="ts">
// The old WordPress address (/سیاست-حفظ-حریم-خصوصی) redirects here: see server/middleware/legacy-redirects.ts
const page = await useStaticPage('privacy')
</script>

<template>
  <ContentPage :page="page" />
</template>
