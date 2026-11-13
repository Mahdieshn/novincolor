<script setup lang="ts">
import { Badge } from '@/components/ui/badge'
import { Button } from '@/components/ui/button'
import type { ProductDetail } from '~/types/api'

const route = useRoute()
const slug = computed(() => String(route.params.slug))

const { data: product, error, refresh } = await useFetch<ProductDetail>(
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
  <div v-if="error" class="rounded-xl border border-destructive/40 p-8 text-center" role="alert">
    <p class="text-destructive">{{ toApiError(error).message }}</p>
    <Button class="mt-3" variant="outline" size="sm" @click="refresh()">تلاش دوباره</Button>
  </div>

  <article v-else-if="product">
    <nav class="mb-4 text-sm text-muted-foreground" aria-label="مسیر صفحه">
      <ol class="flex flex-wrap items-center gap-1">
        <li><NuxtLink to="/" class="hover:text-foreground">خانه</NuxtLink></li>
        <template v-if="category">
          <li aria-hidden="true">/</li>
          <li><NuxtLink :to="categoryPath(category.slug)" class="hover:text-foreground">{{ category.name }}</NuxtLink></li>
        </template>
        <li aria-hidden="true">/</li>
        <li class="text-foreground">{{ product.name }}</li>
      </ol>
    </nav>

    <div class="grid gap-5 md:grid-cols-2 md:gap-8">
      <ProductGallery :images="gallery" :name="product.name" />

      <div class="flex flex-col gap-4">
        <div>
          <p v-if="product.brand" class="text-sm text-muted-foreground">{{ product.brand.name }}</p>
          <h1 class="text-xl font-bold leading-9 sm:text-2xl">{{ product.name }}</h1>
          <p v-if="product.sku" class="mt-1 text-xs text-muted-foreground">
            کد محصول: <bdi dir="ltr">{{ product.sku }}</bdi>
          </p>
        </div>

        <div class="rounded-xl border p-4">
          <template v-if="product.in_stock">
            <Price
              class="text-lg"
              :price="product.price"
              :sale-price="product.sale_price"
              :final-price="product.final_price"
            />
          </template>
          <Badge v-else variant="secondary">ناموجود</Badge>
        </div>

        <AddToCart v-if="product.in_stock" :product-id="product.id" :price="product.final_price" />

        <div
          v-if="product.short_description"
          class="product-html text-sm leading-7"
          v-html="product.short_description"
        />

        <dl v-if="product.weight_grams" class="text-sm text-muted-foreground">
          <dt class="inline">وزن:</dt>
          <dd class="inline">{{ formatNumber(product.weight_grams) }} گرم</dd>
        </dl>
      </div>
    </div>

    <section v-if="product.attributes.length" class="mt-10">
      <h2 class="mb-3 text-lg font-bold">مشخصات</h2>
      <div class="overflow-x-auto rounded-xl border"><table class="w-full text-sm">
        <tbody>
          <tr v-for="(attr, i) in product.attributes" :key="i" class="border-b last:border-0 odd:bg-muted/40">
            <th scope="row" class="w-1/3 px-4 py-2 text-start font-medium">{{ attr.name }}</th>
            <td class="px-4 py-2">{{ attr.value }}</td>
          </tr>
        </tbody>
      </table></div>
    </section>

    <section v-if="product.description" class="mt-10">
      <h2 class="mb-3 text-lg font-bold">توضیحات</h2>
      <!-- Trusted HTML written by the shop owner (see guide section 7/12). Never use v-html for user input. -->
      <div class="product-html leading-8" v-html="product.description" />
    </section>
  </article>
</template>

<style>
/* Styles for the shop owner's HTML (imported from WordPress). Tailwind's reset removed list styles etc. */
.product-html ul { list-style: disc; padding-inline-start: 1.5rem; margin-block: 0.5rem; }
.product-html ol { list-style: decimal; padding-inline-start: 1.5rem; margin-block: 0.5rem; }
.product-html p { margin-block: 0.5rem; }
.product-html a { color: var(--primary); text-decoration: underline; }
.product-html img { max-width: 100%; height: auto; border-radius: 0.5rem; }
.product-html h2, .product-html h3, .product-html h4 { font-weight: 700; margin-block: 1rem 0.5rem; }
.product-html table { display: block; max-width: 100%; overflow-x: auto; border-collapse: collapse; }
.product-html td, .product-html th { border: 1px solid var(--border); padding: 0.4rem 0.6rem; }
</style>
