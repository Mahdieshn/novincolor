<script setup lang="ts">
import { Button } from '@/components/ui/button'
import { Checkbox } from '@/components/ui/checkbox'
import { Input } from '@/components/ui/input'
import { Label } from '@/components/ui/label'
import { Select, SelectContent, SelectItem, SelectTrigger, SelectValue } from '@/components/ui/select'

// The category filter is shown only where the page does not already fix the category.
defineProps<{ withCategory?: boolean }>()

const { filters, activeCount, update, toggle, reset } = useProductFilters()
// This component can be mounted twice (sidebar and mobile Sheet): ids must be unique.
const uid = useId()
// No top-level await here: this component is also rendered inside a Sheet (teleported,
// outside Suspense). ProductListing already awaits the same `useBrands()` key.
const { data: brands } = useBrands()
const { data: categories } = useCategories()

// Price inputs are applied with the button, not on every keystroke.
const minPrice = ref(filters.value.minPrice)
const maxPrice = ref(filters.value.maxPrice)
watch(() => [filters.value.minPrice, filters.value.maxPrice], ([min, max]) => {
  minPrice.value = min ?? ''
  maxPrice.value = max ?? ''
})

function applyPrice() {
  const clean = (v: string) => toLatinDigits(v).replace(/\D/g, '') || undefined
  return update({ min_price: clean(minPrice.value), max_price: clean(maxPrice.value) })
}
</script>

<template>
  <div class="flex flex-col gap-5">
    <div class="grid gap-2">
      <Label>مرتب‌سازی</Label>
      <Select
        :model-value="filters.ordering"
        @update:model-value="(v) => update({ ordering: v === 'default' ? undefined : String(v) })"
      >
        <SelectTrigger class="w-full"><SelectValue /></SelectTrigger>
        <SelectContent>
          <SelectItem v-for="o in ORDERINGS" :key="o.value" :value="o.value">{{ o.label }}</SelectItem>
        </SelectContent>
      </Select>
    </div>

    <fieldset v-if="withCategory && categories?.length" class="grid gap-2">
      <legend class="mb-1 text-sm font-medium">دسته‌بندی</legend>
      <div class="grid max-h-56 gap-2 overflow-y-auto">
        <div v-for="c in categories" :key="c.id" class="flex items-center gap-2">
          <Checkbox
            :id="`${uid}-cat-${c.id}`"
            :model-value="filters.category.includes(c.slug)"
            @update:model-value="toggle('category', c.slug)"
          />
          <Label :for="`${uid}-cat-${c.id}`" class="cursor-pointer font-normal">{{ c.name }}</Label>
        </div>
      </div>
    </fieldset>

    <fieldset v-if="brands?.length" class="grid gap-2">
      <legend class="mb-1 text-sm font-medium">برند</legend>
      <div class="grid max-h-56 gap-2 overflow-y-auto">
        <div v-for="b in brands" :key="b.id" class="flex items-center gap-2">
          <Checkbox
            :id="`${uid}-brand-${b.id}`"
            :model-value="filters.brand.includes(b.slug)"
            @update:model-value="toggle('brand', b.slug)"
          />
          <Label :for="`${uid}-brand-${b.id}`" class="cursor-pointer font-normal">{{ b.name }}</Label>
        </div>
      </div>
    </fieldset>

    <div class="flex items-center gap-2">
      <Checkbox
        :id="`${uid}-stock`"
        :model-value="filters.inStock"
        @update:model-value="(v) => update({ in_stock: v === true ? '1' : undefined })"
      />
      <Label :for="`${uid}-stock`" class="cursor-pointer font-normal">فقط کالاهای موجود</Label>
    </div>

    <div class="flex items-center gap-2">
      <Checkbox
        :id="`${uid}-featured`"
        :model-value="filters.featured"
        @update:model-value="(v) => update({ featured: v === true ? '1' : undefined })"
      />
      <Label :for="`${uid}-featured`" class="cursor-pointer font-normal">فقط محصولات منتخب</Label>
    </div>

    <form class="grid gap-2" @submit.prevent="applyPrice">
      <Label>محدوده قیمت (تومان)</Label>
      <div class="flex items-center gap-2">
        <Input v-model="minPrice" inputmode="numeric" dir="ltr" placeholder="از" aria-label="حداقل قیمت" />
        <Input v-model="maxPrice" inputmode="numeric" dir="ltr" placeholder="تا" aria-label="حداکثر قیمت" />
      </div>
      <Button type="submit" variant="secondary" size="sm">اعمال قیمت</Button>
    </form>

    <Button v-if="activeCount > 0" variant="ghost" size="sm" @click="reset()">
      حذف فیلترها ({{ formatNumber(activeCount) }})
    </Button>
  </div>
</template>
