<script setup lang="ts">
const page = await useStaticPage('terms')
</script>

<template>
  <ContentPage :page="page" />
</template>
