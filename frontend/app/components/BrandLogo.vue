<script setup lang="ts">
// The logo comes from one cached sprite (public/brand/logo-sprite.svg). Its white parts use currentColor,
// so the colour follows CSS: put text-logo-ink on a parent (dark on the light theme, light on the dark one)
// or text-brand-ivory on a fixed dark surface. The orange stays orange.
// The outer viewBox must start at 0 0 and only carry the size: the <symbol> inside the sprite brings its own
// viewBox and is stretched over the outer viewport (an offset origin here would crop the symbol).
const BOXES = {
  mark: { viewBox: '0 0 1794 1161', ratio: 1794 / 1161 },
  horizontal: { viewBox: '0 0 5101.9 1161', ratio: 5101.9 / 1161 },
  stacked: { viewBox: '0 0 2162 1911', ratio: 2162 / 1911 },
} as const

defineProps<{ variant: keyof typeof BOXES; label?: string }>()
</script>

<template>
  <svg
    xmlns="http://www.w3.org/2000/svg"
    :viewBox="BOXES[variant].viewBox"
    :style="{ aspectRatio: BOXES[variant].ratio }"
    role="img"
    :aria-label="label ?? 'نوین‌کالر'"
    :aria-hidden="label === '' ? 'true' : undefined"
  >
    <use :href="`/brand/logo-sprite.svg#${variant}`" />
  </svg>
</template>
