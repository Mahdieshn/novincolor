<script setup lang="ts">
// Height-animated disclosure body. The caller owns the toggle button (aria-expanded / aria-controls).
defineProps<{ open: boolean }>()
</script>

<template>
  <div class="collapse-body" :data-open="open" :inert="!open">
    <div class="collapse-inner"><slot /></div>
  </div>
</template>

<style scoped>
.collapse-body {
  display: grid;
  grid-template-rows: 0fr;
  visibility: hidden;
  transition: grid-template-rows .35s cubic-bezier(.4, 0, .2, 1), visibility 0s linear .35s;
}
.collapse-body[data-open='true'] {
  grid-template-rows: 1fr;
  visibility: visible;
  transition-delay: 0s;
}
.collapse-inner { min-height: 0; overflow: hidden; }
@media (prefers-reduced-motion: reduce) {
  .collapse-body, .collapse-body[data-open='true'] { transition: none; }
}
</style>
