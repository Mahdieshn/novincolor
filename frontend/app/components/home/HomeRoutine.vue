<script setup lang="ts">
import type { HomeSection } from '~/types/homepage'
import { ArrowLeft, Check } from '@lucide/vue'
const props = defineProps<{ section: HomeSection }>()
const routines = computed(() => props.section.items)
const selected = ref(0)
const routine = computed(() => routines.value[selected.value]!)
watch(() => routines.value.length, (count) => { selected.value = Math.max(0, Math.min(selected.value, count - 1)) })
const tabButtons = ref<HTMLButtonElement[]>([])
function changeTab(event: KeyboardEvent) {
  let next = selected.value
  if (event.key === 'ArrowLeft') next = (next + 1) % routines.value.length
  else if (event.key === 'ArrowRight') next = (next + routines.value.length - 1) % routines.value.length
  else if (event.key === 'Home') next = 0
  else if (event.key === 'End') next = routines.value.length - 1
  else return
  event.preventDefault(); selected.value = next; tabButtons.value[next]?.focus()
}
</script>

<template>
  <section id="care-routine" aria-labelledby="routine-title" class="scroll-mt-32">
    <div class="mb-8 text-center"><p class="home-eyebrow">{{ section.eyebrow }}</p><h2 id="routine-title" class="home-title">{{ section.title }}</h2><p class="mt-3 text-sm leading-7 text-muted-foreground">{{ section.description }}</p></div>
    <div class="mx-auto mb-8 flex max-w-xl gap-1 rounded-2xl border bg-card p-1.5" role="tablist" aria-label="نوع مراقبت خودرو" @keydown="changeTab"><button v-for="(item, index) in routines" :id="`routine-tab-${index}`" :key="item.id" ref="tabButtons" type="button" role="tab" :aria-selected="selected === index" aria-controls="routine-panel" :tabindex="selected === index ? 0 : -1" class="routine-tab" :class="{ selected: selected === index }" @click="selected = index"><component :is="homeIcon(item.icon)" class="size-4 shrink-0" /><span>{{ item.title }}</span></button></div>
    <div id="routine-panel" role="tabpanel" :aria-labelledby="`routine-tab-${selected}`" tabindex="0" class="grid overflow-hidden rounded-[2rem] border bg-card lg:grid-cols-[.85fr_1.15fr]">
      <div class="relative min-h-64 overflow-hidden lg:min-h-full"><img v-if="routine.image" :src="routine.image" :alt="routine.image_alt || routine.title" width="1024" height="1024" loading="lazy" class="absolute size-full object-cover"><span class="absolute bottom-5 start-5 inline-flex items-center gap-2 rounded-full bg-[#fff8ed]/95 px-4 py-2 text-xs text-[#482318] shadow-sm"><Check class="size-4" /> {{ section.note }}</span></div>
      <div class="p-6 sm:p-10"><h3 class="font-display text-xl font-bold leading-9 sm:text-2xl">{{ routine.caption }}</h3><p class="mt-3 text-sm leading-8 text-muted-foreground">{{ routine.description }}</p><ol class="my-7 space-y-5"><li v-for="(step, index) in routine.steps" :key="step.id" class="flex gap-4"><span class="flex size-9 shrink-0 items-center justify-center rounded-xl bg-muted text-sm font-bold text-primary">{{ formatNumber(index + 1) }}</span><div><NuxtLink :to="step.link_url || undefined" class="inline-flex items-center gap-2 text-sm font-bold hover:text-primary">{{ step.title }} <ArrowLeft class="size-3.5" /></NuxtLink><p class="mt-1 text-xs leading-6 text-muted-foreground">{{ step.description }}</p></div></li></ol><NuxtLink v-if="routine.link_url && section.link_label" :to="routine.link_url" class="home-action">{{ section.link_label }} <ArrowLeft class="size-4" /></NuxtLink></div>
    </div>
  </section>
</template>

<style scoped>
.routine-tab { display: flex; flex: 1; align-items: center; justify-content: center; gap: .5rem; padding: 13px 8px; border-radius: 12px; font-size: .8rem; font-weight: 600; color: var(--muted-foreground); cursor: pointer; transition: background .2s; }.routine-tab.selected { background: var(--primary); color: var(--primary-foreground); }.routine-tab:focus-visible { outline: 2px solid var(--ring); outline-offset: 2px; }@media(max-width: 420px) { .routine-tab { flex-direction: column; font-size: .7rem; gap: .35rem; } }
</style>
