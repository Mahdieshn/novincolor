<script setup lang="ts">
import { ChevronDown, ChevronLeft, CircleCheck, CircleMinus, ClipboardList, FileText, FolderOpen, PackageSearch, Tag, UserRound } from '@lucide/vue'
import { useResizeObserver } from '@vueuse/core'
import { Button } from '@/components/ui/button'
import type { ProductDetail } from '~/types/api'

const route = useRoute()
const slug = computed(() => String(route.params.slug))

const { data: product, error, refresh, status } = await useFetch<ProductDetail>(
  () => `/api/products/${encodeURIComponent(slug.value)}/`,
)

// Real 404 for unknown or inactive products (SEO): not a 200 page saying "not found".
if (error.value?.statusCode === 404) {
  throw createError({ statusCode: 404, statusMessage: 'محصول پیدا نشد', fatal: true })
}

// Description fallback: plain-text excerpt of short_description (about 160 chars).
function excerpt(html: string, max = 160): string {
  const text = html
    .replace(/<[^>]*>/g, ' ')
    .replace(/&nbsp;/g, ' ')
    .replace(/&amp;/g, '&')
    .replace(/\s+/g, ' ')
    .trim()
  return text.length > max ? `${text.slice(0, max - 1).trimEnd()}…` : text
}

const url = useRequestURL()
const canonical = computed(() => `${url.origin}${productPath(slug.value)}`)
const category = computed(() => product.value?.categories[0])
const gallery = computed(() => {
  const p = product.value
  if (!p) return []
  return p.images.length ? p.images : p.image ? [p.image] : []
})
const description = computed(() => {
  const p = product.value
  return p ? p.seo_description || excerpt(p.short_description) || undefined : undefined
})
const imageUrl = computed(() => {
  const first = gallery.value[0]
  return first ? `${url.origin}${first.url}` : undefined
})

const descriptionContent = useTemplateRef<HTMLElement>('descriptionContent')
const specsOpen = ref(true)
const descriptionExpanded = ref(false)
const descriptionOverflows = ref(false)
const descriptionHeight = ref(0)
const descriptionCollapsed = computed(() => descriptionOverflows.value && !descriptionExpanded.value)

useResizeObserver(descriptionContent, ([entry]) => {
  if (!entry) return
  const lineHeight = Number.parseFloat(getComputedStyle(entry.target).lineHeight)
  descriptionHeight.value = entry.contentRect.height
  descriptionOverflows.value = entry.contentRect.height > 3 * lineHeight + 1
})

watch(() => product.value?.id, () => {
  descriptionExpanded.value = false
  descriptionOverflows.value = false
})

useSeoMeta({
  title: () => product.value?.seo_title,
  description,
  ogTitle: () => product.value?.seo_title,
  ogDescription: description,
  ogImage: imageUrl,
  ogType: 'website',
})
useHead({
  link: [{ rel: 'canonical', href: canonical }],
})

// Product JSON-LD. priceCurrency is deliberately omitted: ISO 4217 has no toman and
// the choice (IRR x10 vs. omitting) is an open decision for the project owner.
useHead({
  script: computed(() => {
    const p = product.value
    if (!p) return []
    return [{
      type: 'application/ld+json',
      innerHTML: JSON.stringify({
        '@context': 'https://schema.org',
        '@type': 'Product',
        name: p.name,
        image: gallery.value.map((i) => `${url.origin}${i.url}`),
        ...(p.sku ? { sku: p.sku } : {}),
        ...(p.brand ? { brand: { '@type': 'Brand', name: p.brand.name } } : {}),
        offers: {
          '@type': 'Offer',
          url: canonical.value,
          price: p.final_price,
          availability: p.in_stock ? 'https://schema.org/InStock' : 'https://schema.org/OutOfStock',
        },
      }).replace(/</g, '\u003c'),
    }]
  }),
})
</script>

<template>
  <div v-if="error" class="rounded-2xl border border-destructive/40 bg-card p-8 text-center" role="alert">
    <p class="text-destructive">{{ toApiError(error).message }}</p>
    <Button class="mt-4" variant="outline" :disabled="status === 'pending'" @click="refresh()">تلاش دوباره</Button>
  </div>

  <p v-else-if="status === 'pending'" class="p-8 text-center text-muted-foreground" role="status">
    در حال دریافت اطلاعات محصول…
  </p>

  <article v-else-if="product" class="mx-auto max-w-[66rem] pb-10">
    <nav class="mb-5 text-xs text-muted-foreground sm:mb-7 sm:text-sm" aria-label="مسیر صفحه">
      <ol class="flex flex-wrap items-center gap-x-2 gap-y-1">
        <li><NuxtLink to="/" class="product-link">خانه</NuxtLink></li>
        <li class="flex items-center gap-2">
          <ChevronLeft aria-hidden="true" class="size-3.5 shrink-0" />
          <NuxtLink :to="category ? categoryPath(category.slug) : '/products'" class="product-link">
            {{ category?.name || 'فروشگاه' }}
          </NuxtLink>
        </li>
        <li class="flex min-w-0 items-baseline gap-2 text-foreground" aria-current="page">
          <ChevronLeft aria-hidden="true" class="size-3.5 shrink-0 self-center" />
          <span class="min-w-0 wrap-anywhere">{{ product.name }}</span>
        </li>
      </ol>
    </nav>

    <div class="product-hero">
      <header class="product-title min-w-0">
        <h1
          class="product-name font-display font-extrabold text-foreground"
          :class="{ 'product-name--long': product.name.length > 64 }"
        >
          {{ product.name }}
        </h1>
      </header>

      <div v-if="product.short_description || product.brand || product.categories.length" class="product-info min-w-0">
        <div v-if="product.short_description" class="product-html text-sm leading-7 text-muted-foreground sm:text-base sm:leading-8" v-html="product.short_description" />
        <dl v-if="product.brand || product.categories.length" class="grid grid-cols-[max-content_minmax(0,1fr)] items-start gap-2.5 text-sm" :class="product.short_description ? 'mt-4 border-t pt-4' : ''">
          <template v-if="product.brand">
            <dt class="flex min-h-6 items-center gap-2 text-muted-foreground">
              <Tag aria-hidden="true" class="size-4" />
              برند
            </dt>
            <dd class="flex min-w-0 wrap-anywhere">
              <NuxtLink :to="{ path: '/products', query: { brand: product.brand.slug } }" class="product-link product-meta-link min-w-0 leading-6">
                <bdi>{{ product.brand.name }}</bdi>
              </NuxtLink>
            </dd>
          </template>
          <template v-if="product.categories.length">
            <dt class="flex min-h-6 items-center gap-2 text-muted-foreground">
              <FolderOpen aria-hidden="true" class="size-4" />
              دسته‌بندی
            </dt>
            <dd class="product-meta-list flex min-w-0 flex-wrap gap-x-1 gap-y-0.5">
              <NuxtLink
                v-for="item in product.categories"
                :key="item.id"
                :to="categoryPath(item.slug)"
                class="product-link product-meta-link min-w-0 leading-6 wrap-anywhere"
              >
                {{ item.name }}
              </NuxtLink>
            </dd>
          </template>
        </dl>
      </div>

      <ProductGallery :key="product.id" :images="gallery" :name="product.name" class="product-gallery min-w-0" />

      <div data-purchase-card class="purchase-card min-w-0 overflow-hidden rounded-[1.6rem] border bg-card">
        <div class="purchase-price flex flex-wrap items-center justify-between gap-x-3 gap-y-3 px-5 py-4">
          <div>
            <p v-if="product.in_stock" class="mb-1 text-xs font-medium text-brand-ivory/75">قیمت محصول</p>
            <Price
              v-if="product.in_stock"
              class="text-xl sm:text-2xl"
              :price="product.price"
              :sale-price="product.sale_price"
              :final-price="product.final_price"
            />
            <p v-else class="text-lg font-bold">فعلاً ناموجود</p>
          </div>
          <span v-if="product.in_stock" class="inline-flex items-center gap-1.5 rounded-full border border-brand-ivory/20 bg-brand-ivory/10 px-3 py-1 text-xs font-medium">
            <CircleCheck aria-hidden="true" class="size-4 text-brand-orange" />
            موجود در انبار
          </span>
          <CircleMinus v-else aria-hidden="true" class="size-6 text-brand-ivory/75" />
        </div>

        <div v-if="product.in_stock" class="p-4 lg:p-3.5">
          <AddToCart :key="product.id" :product-id="product.id" :price="product.final_price" />
          <p v-if="product.sale_price !== null && product.final_price < product.price" class="mt-2 text-xs font-medium text-primary">
            {{ formatToman(product.price - product.final_price) }} کمتر از قیمت عادی
          </p>
        </div>

        <ul v-if="product.in_stock" class="flex flex-wrap items-center justify-center gap-x-4 gap-y-2 border-t bg-muted/40 px-4 py-3 text-center text-xs text-muted-foreground">
          <li class="inline-flex items-center gap-1.5">
            <UserRound aria-hidden="true" class="size-4 shrink-0 text-primary" />
            خرید بدون ورود
          </li>
          <li class="inline-flex items-center gap-1.5">
            <PackageSearch aria-hidden="true" class="size-4 shrink-0 text-primary" />
            پیگیری وضعیت سفارش
          </li>
        </ul>
      </div>
    </div>

    <StickyAddToCart v-if="product.in_stock" :key="product.id" :product-id="product.id" :price="product.final_price" />

    <div :key="product.id" class="mt-8 grid gap-4 sm:mt-10">
      <section id="product-specifications" class="min-w-0 rounded-[1.6rem] border bg-card">
        <button type="button" class="product-disclosure flex w-full cursor-pointer items-center justify-between gap-3 rounded-[1.6rem] px-4 py-3 text-start hover:bg-muted/40 sm:px-6" :aria-expanded="specsOpen" aria-controls="product-specifications-body" @click="specsOpen = !specsOpen">
          <span class="product-section-title">
            <ClipboardList aria-hidden="true" />
            مشخصات محصول
          </span>
          <ChevronDown aria-hidden="true" class="size-5 shrink-0 text-primary transition-transform duration-300" :class="{ 'rotate-180': specsOpen }" />
        </button>

        <Collapse id="product-specifications-body" :open="specsOpen"><div class="border-t p-4 sm:px-6">
          <div v-if="product.attributes.length" class="mx-auto max-w-lg overflow-hidden rounded-xl border">
            <table class="w-full table-fixed text-center text-sm">
              <caption class="sr-only">مشخصات محصول</caption>
              <tbody class="divide-y">
                <tr v-for="(attr, index) in product.attributes" :key="index" class="odd:bg-muted/40">
                  <th scope="row" class="w-2/5 px-3 py-2.5 font-normal wrap-anywhere text-muted-foreground sm:px-4">{{ attr.name }}</th>
                  <td class="px-3 py-2.5 font-medium wrap-anywhere sm:px-4"><bdi>{{ attr.value }}</bdi></td>
                </tr>
              </tbody>
            </table>
          </div>
          <p v-else class="text-sm text-muted-foreground">برای این محصول هنوز مشخصاتی ثبت نشده است.</p>
        </div></Collapse>
      </section>

      <section id="product-description" class="min-w-0 rounded-[1.6rem] border bg-card" aria-labelledby="product-description-title">
        <div class="flex items-center justify-between gap-3 px-4 py-3 sm:px-6">
          <h2 id="product-description-title" class="product-section-title">
            <FileText aria-hidden="true" />
            توضیحات محصول
          </h2>
          <Button
            v-if="descriptionOverflows"
            type="button"
            variant="ghost"
            size="icon"
            class="-me-2 size-9 shrink-0 cursor-pointer text-primary"
            :aria-expanded="descriptionExpanded"
            :aria-label="descriptionExpanded ? 'بستن توضیحات کامل' : 'نمایش کامل توضیحات'"
            aria-controls="product-description-body"
            @click="descriptionExpanded = !descriptionExpanded"
          >
            <ChevronDown aria-hidden="true" class="size-5" :class="{ 'rotate-180': descriptionExpanded }" />
          </Button>
        </div>
        <div v-if="product.description" id="product-description-body" class="border-t px-4 py-4 text-muted-foreground sm:px-6">
          <p v-if="descriptionCollapsed" class="sr-only">{{ excerpt(product.description, 320) }}</p>
          <div
            class="description-wrap leading-8"
            :style="!descriptionOverflows ? { maxBlockSize: 'none' } : descriptionExpanded ? { maxBlockSize: `${descriptionHeight}px` } : undefined"
            :class="{ 'description-fade': descriptionCollapsed }"
            :inert="descriptionCollapsed"
          >
            <!-- Trusted HTML maintained by the shop owner. -->
            <div ref="descriptionContent" class="product-html description-content flow-root" v-html="product.description" />
          </div>
        </div>
        <p v-else class="border-t px-4 py-4 text-sm text-muted-foreground sm:px-6">برای این محصول هنوز توضیحاتی ثبت نشده است.</p>
      </section>

      <CommentSection :endpoint="`/api/products/${encodeURIComponent(slug)}/comments/`" title="نظرات کاربران" />
    </div>
  </article>
</template>

<style scoped>
.product-hero {
  display: grid;
  grid-template-areas: 'title' 'gallery' 'info' 'purchase';
  grid-template-columns: minmax(0, 1fr);
  row-gap: 1rem;
}

.product-title { grid-area: title; }
.product-gallery { grid-area: gallery; }
.product-info { grid-area: info; }
.purchase-card { grid-area: purchase; }
.product-name {
  font-size: clamp(1.55rem, 2.8vw, 2.5rem);
  line-height: 1.45;
  overflow-wrap: anywhere;
}

.product-name--long {
  font-size: clamp(1.375rem, 2.3vw, 1.875rem);
}

.purchase-price {
  --primary: var(--brand-ivory);
  --muted-foreground: color-mix(in srgb, var(--brand-ivory) 75%, transparent);
  background: linear-gradient(110deg, var(--brand-deep), var(--brand-maroon));
  color: var(--brand-ivory);
}

.product-link {
  border-radius: .25rem;
  text-underline-offset: .28em;
}

.product-meta-link {
  color: var(--primary);
  font-weight: 600;
  text-decoration: underline;
  text-decoration-thickness: 1px;
  text-decoration-color: color-mix(in srgb, var(--primary) 40%, transparent);
  transition: text-decoration-color .15s;
}

.product-meta-link:hover {
  text-decoration-color: var(--primary);
}

.product-meta-list > .product-meta-link:not(:last-child)::after {
  content: '،';
  display: inline-block;
  margin-inline-start: .15rem;
  color: var(--muted-foreground);
  text-decoration: none;
}

.product-link:hover {
  color: var(--primary);
  text-decoration: underline;
}

.product-link:focus-visible,
.product-disclosure:focus-visible {
  outline: 2px solid var(--ring);
  outline-offset: 3px;
}

.product-section-title {
  display: flex;
  align-items: center;
  gap: .75rem;
  font-family: var(--font-display);
  font-size: clamp(1.05rem, 2vw, 1.3rem);
  font-weight: 750;
}

.product-section-title svg {
  box-sizing: content-box;
  width: 1.15rem;
  height: 1.15rem;
  padding: .55rem;
  border-radius: .7rem;
  background: var(--muted);
  color: var(--primary);
}

@media (min-width: 56rem) {
  .product-hero {
    grid-template-areas: 'gallery title' 'gallery info' 'gallery purchase';
    grid-template-columns: minmax(0, 20rem) minmax(0, 1fr);
    grid-template-rows: auto auto 1fr;
    align-items: start;
    column-gap: 1.5rem;
    row-gap: 0;
  }

  .product-info { margin-block-start: .75rem; }
  .purchase-card { margin-block-start: 1rem; }
}

@media (min-width: 64rem) {
  .product-hero {
    grid-template-areas: 'gallery title purchase' 'gallery info purchase';
    grid-template-columns: 20rem minmax(0, 1fr) 20.5rem;
    grid-template-rows: auto 1fr;
  }

  /* The card spans the title+info rows, so it stays in view while the short description scrolls, then
     leaves with it. Phones use the floating StickyAddToCart pill instead. */
  .purchase-card { margin-block-start: 0; position: sticky; top: 8.5rem; }
}

.product-html { overflow-wrap: anywhere; }
.product-html :deep(ul) { list-style: disc; padding-inline-start: 1.5rem; margin-block: .5rem; }
.product-html :deep(ol) { list-style: decimal; padding-inline-start: 1.5rem; margin-block: .5rem; }
.product-html :deep(p) { margin-block: .65rem; }
.product-html :deep(a) { color: var(--primary); text-decoration: underline; }
.product-html :deep(img) { max-width: 100%; height: auto; border-radius: .75rem; }
.product-html :deep(:is(h2, h3, h4)) { color: var(--foreground); font-weight: 700; margin-block: 1.25rem .5rem; }
.product-html :deep(table) { display: block; max-width: 100%; overflow-x: auto; border-collapse: collapse; }
.product-html :deep(:is(td, th)) { border: 1px solid var(--border); padding: .4rem .6rem; }
.description-content :deep(> :first-child) { margin-block-start: 0; }
.description-content :deep(> :last-child) { margin-block-end: 0; }
.description-wrap { max-block-size: 3lh; overflow: clip; transition: max-block-size .35s cubic-bezier(.4, 0, .2, 1); }
@media (prefers-reduced-motion: reduce) { .description-wrap { transition: none; } }
.description-fade { mask-image: linear-gradient(to bottom, #000 65%, transparent); }
</style>
