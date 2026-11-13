<script setup lang="ts">
const page = await useStaticPage('about')
</script>

<template>
  <ContentPage :page="page" />
</template>
