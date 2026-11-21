<script setup lang="ts">
import { ChevronDown } from '@lucide/vue'
import { Checkbox } from '@/components/ui/checkbox'
import { SliderRange, SliderRoot, SliderThumb, SliderTrack } from 'reka-ui'

const props = defineProps<{ withCategory?: boolean; hideBrand?: boolean; priceBounds?: { min?: number; max?: number } }>()
const { filters, update, toggle } = useProductFilters()
const uid = useId()
const { data: brands } = useBrands()
const { data: categories } = useCategories()

const optionGroups = computed(() => ([
  { key: 'category', label: 'دسته‌بندی', options: props.withCategory ? categories.value : undefined },
  { key: 'brand', label: 'برند', options: props.hideBrand ? undefined : brands.value },
] as const).filter(group => group.options?.length))

const priceScale = computed(() => {
  const { min, max } = props.priceBounds ?? {}
  if (min === undefined || max === undefined || min === max) return
  // Round outwards so the endpoints stay reachable with a useful keyboard increment.
  const step = Math.max(1, 10 ** Math.floor(Math.log10((max - min) / 80)))
  return { min: Math.floor(min / step) * step, max: Math.ceil(max / step) * step, step }
})

const selectedPrices = ref<number[]>([])
watch([priceScale, () => filters.value.minPrice, () => filters.value.maxPrice], ([scale, min, max]) => {
  if (!scale) return
  const high = /^\d+$/.test(max) ? Math.min(scale.max, Math.max(scale.min, Number(max))) : scale.max
  const low = /^\d+$/.test(min) ? Math.min(high, Math.max(scale.min, Number(min))) : scale.min
  selectedPrices.value = [low, high]
}, { immediate: true })

function commitPrice([min, max]: number[]) {
  const scale = priceScale.value
  if (!scale || min === undefined || max === undefined) return
  return update({
    min_price: min === scale.min ? undefined : String(min),
    max_price: max === scale.max ? undefined : String(max),
  })
}
</script>

<template>
  <div class="divide-y">
    <details v-for="group in optionGroups" :key="group.key" open class="group">
      <summary class="filter-summary">
        <span>{{ group.label }}</span>
        <span v-if="filters[group.key].length" class="rounded bg-muted px-1.5 text-xs leading-5 text-primary">
          {{ formatNumber(filters[group.key].length) }}
        </span>
        <ChevronDown class="ms-auto size-4 text-muted-foreground transition-transform group-open:rotate-180 motion-reduce:transition-none" aria-hidden="true" />
      </summary>
      <fieldset class="min-w-0 px-3 pb-3">
        <legend class="sr-only">{{ group.label }}</legend>
        <div class="grid max-h-44 gap-0.5 overflow-y-auto overscroll-contain pe-1 [scrollbar-gutter:stable]">
          <label
            v-for="option in group.options"
            :key="option.id"
            :for="`${uid}-${group.key}-${option.id}`"
            class="filter-option"
            :class="{ 'bg-accent/70 font-semibold text-accent-foreground': filters[group.key].includes(option.slug) }"
          >
            <Checkbox
              :id="`${uid}-${group.key}-${option.id}`"
              :model-value="filters[group.key].includes(option.slug)"
              class="cursor-pointer bg-card"
              @update:model-value="toggle(group.key, option.slug)"
            />
            <span class="min-w-0 flex-1 wrap-anywhere">{{ option.name }}</span>
          </label>
        </div>
      </fieldset>
    </details>

    <fieldset class="px-3 pt-3 pb-3.5">
      <legend class="sr-only">وضعیت محصول</legend>
      <p aria-hidden="true" class="px-1 pt-0.5 pb-1 text-sm font-bold">وضعیت محصول</p>
      <label :for="`${uid}-stock`" class="filter-option">
        <Checkbox
          :id="`${uid}-stock`"
          :model-value="filters.inStock"
          class="cursor-pointer bg-card"
          @update:model-value="(value) => update({ in_stock: value === true ? '1' : undefined })"
        />
        <span>فقط کالاهای موجود</span>
      </label>
      <label :for="`${uid}-featured`" class="filter-option">
        <Checkbox
          :id="`${uid}-featured`"
          :model-value="filters.featured"
          class="cursor-pointer bg-card"
          @update:model-value="(value) => update({ featured: value === true ? '1' : undefined })"
        />
        <span>فقط محصولات منتخب</span>
      </label>
    </fieldset>

    <details open class="group">
      <summary class="filter-summary">
        <span>محدوده قیمت</span>
        <span class="text-xs font-normal text-muted-foreground">تومان</span>
        <ChevronDown class="ms-auto size-4 text-muted-foreground transition-transform group-open:rotate-180 motion-reduce:transition-none" aria-hidden="true" />
      </summary>
      <div v-if="priceScale" class="px-4 pb-4">
        <SliderRoot
          v-model="selectedPrices"
          dir="rtl"
          :min="priceScale.min"
          :max="priceScale.max"
          :step="priceScale.step"
          class="relative flex h-11 w-full touch-none items-center select-none"
          @value-commit="commitPrice"
        >
          <SliderTrack class="relative h-1.5 w-full grow cursor-pointer overflow-hidden rounded-full bg-input">
            <SliderRange class="absolute h-full rounded-full bg-primary" />
          </SliderTrack>
          <SliderThumb
            v-for="(label, index) in ['حداقل قیمت', 'حداکثر قیمت']"
            :key="label"
            :aria-label="label"
            :aria-valuetext="formatToman(selectedPrices[index] ?? 0)"
            class="group/thumb grid size-9 cursor-grab place-items-center rounded-full outline-none focus-visible:ring-2 focus-visible:ring-ring active:cursor-grabbing"
          >
            <span class="pointer-events-none size-5 rounded-full border-2 border-primary bg-card shadow-sm group-hover/thumb:bg-accent" aria-hidden="true" />
          </SliderThumb>
        </SliderRoot>
        <div class="grid grid-cols-2 gap-2 text-xs tabular-nums">
          <div v-for="(label, index) in ['از', 'تا']" :key="label" class="rounded-lg bg-muted px-2.5 py-2">
            <span class="block text-muted-foreground">{{ label }}</span>
            <span class="block font-bold text-foreground">{{ formatNumber(selectedPrices[index] ?? 0) }}</span>
          </div>
        </div>
      </div>
      <p v-else class="px-4 pb-4 text-sm text-muted-foreground">
        {{ priceBounds?.min === undefined ? 'بازهٔ قیمت در دسترس نیست.' : formatToman(priceBounds.min) }}
      </p>
    </details>
  </div>
</template>

<style scoped>
@reference "../assets/css/tailwind.css";

.filter-summary {
  @apply flex min-h-12 cursor-pointer list-none items-center gap-2 px-4 text-sm font-bold hover:bg-muted/60 focus-visible:outline-2 focus-visible:-outline-offset-2;
}

.filter-summary::-webkit-details-marker { display: none; }

.filter-option {
  @apply flex min-h-10 cursor-pointer items-center gap-2.5 rounded-lg px-2 py-1 text-sm leading-5 transition-colors hover:bg-muted motion-reduce:transition-none;
}
</style>
