<script setup lang="ts">
import { ArrowDown, ChevronLeft, CircleCheck, CircleMinus, ClipboardList, FileText } from '@lucide/vue'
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
      <header class="product-info min-w-0">
        <p v-if="product.brand" class="mb-3 flex items-center gap-2.5 text-sm font-bold text-primary">
          <span aria-hidden="true" class="h-0.5 w-6 shrink-0 bg-brand-orange" />
          <bdi class="wrap-anywhere">{{ product.brand.name }}</bdi>
        </p>
        <h1
          class="product-name font-display font-extrabold text-foreground"
          :class="{ 'product-name--long': product.name.length > 64 }"
        >
          {{ product.name }}
        </h1>
        <div v-if="product.short_description" class="product-html mt-3 text-sm leading-7 text-muted-foreground sm:text-base sm:leading-8" v-html="product.short_description" />
      </header>

      <ProductGallery :key="product.id" :images="gallery" :name="product.name" class="product-gallery min-w-0" />

      <div class="purchase-card min-w-0 overflow-hidden rounded-[1.6rem] border bg-card">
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
        </div>
      </div>
    </div>

    <nav
      v-if="product.description || product.attributes.length"
      class="mt-6 flex flex-wrap gap-x-5 gap-y-1 border-b pb-2"
      aria-label="دسترسی سریع به جزئیات محصول"
    >
      <a v-if="product.description" href="#product-description" class="product-link inline-flex min-h-11 items-center gap-2 text-sm font-semibold">
        معرفی محصول <ArrowDown aria-hidden="true" class="size-3.5 text-primary" />
      </a>
      <a v-if="product.attributes.length" href="#product-specifications" class="product-link inline-flex min-h-11 items-center gap-2 text-sm font-semibold">
        مشخصات محصول <ArrowDown aria-hidden="true" class="size-3.5 text-primary" />
      </a>
    </nav>

    <div v-if="product.description || product.attributes.length" class="product-details mt-8 grid items-start gap-5 sm:mt-10 lg:gap-7" :class="{ 'product-details--split': product.description && product.attributes.length }">
      <section v-if="product.description" id="product-description" class="product-section min-w-0 rounded-[1.6rem] border bg-card p-5 sm:p-8" tabindex="-1" aria-labelledby="product-description-title">
        <h2 id="product-description-title" class="product-section-title">
          <FileText aria-hidden="true" />
          معرفی محصول
        </h2>
        <!-- Trusted HTML maintained by the shop owner. -->
        <div class="product-html mt-5 leading-8 text-muted-foreground" v-html="product.description" />
      </section>

      <section v-if="product.attributes.length" id="product-specifications" class="product-section min-w-0 rounded-[1.6rem] border bg-card p-5 sm:p-8" tabindex="-1" aria-labelledby="product-specifications-title">
        <h2 id="product-specifications-title" class="product-section-title">
          <ClipboardList aria-hidden="true" />
          مشخصات محصول
        </h2>
        <dl class="mt-5 divide-y rounded-xl border text-sm">
          <div v-for="(attr, index) in product.attributes" :key="index" class="grid grid-cols-[minmax(0,1fr)_minmax(0,1.35fr)] gap-3 px-3 py-2.5 first:rounded-t-xl last:rounded-b-xl odd:bg-muted/50 sm:px-4">
            <dt class="wrap-anywhere text-muted-foreground">{{ attr.name }}</dt>
            <dd class="wrap-anywhere font-medium"><bdi>{{ attr.value }}</bdi></dd>
          </div>
        </dl>
      </section>
    </div>
  </article>
</template>

<style scoped>
.product-hero {
  display: flex;
  flex-direction: column;
  gap: 1rem;
}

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

.product-link:hover {
  color: var(--primary);
  text-decoration: underline;
}

.product-link:focus-visible,
.product-section:focus-visible {
  outline: 2px solid var(--ring);
  outline-offset: 3px;
}

.product-section { scroll-margin-top: 10rem; }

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
    display: grid;
    grid-template-areas: 'gallery info' 'gallery purchase';
    grid-template-columns: minmax(0, 20rem) minmax(0, 1fr);
    grid-template-rows: auto 1fr;
    align-items: start;
    column-gap: 1.5rem;
  }

  .product-info { grid-area: info; }
  .product-gallery { grid-area: gallery; }
  .purchase-card { grid-area: purchase; }

  .product-details--split { grid-template-columns: minmax(0, 1.35fr) minmax(0, 1fr); }
}

@media (min-width: 64rem) {
  .product-hero {
    grid-template-areas: 'gallery info purchase';
    grid-template-columns: 20rem minmax(0, 1fr) 20.5rem;
    grid-template-rows: auto;
  }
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
</style>
