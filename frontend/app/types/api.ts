// Shapes of the live Django API. Source of truth: docs/FRONTEND_GUIDE.md section 7
// and docs/openapi.yaml. Money is integer toman.

export interface Paginated<T> {
  count: number
  next: string | null // relative link, or null
  previous: string | null
  results: T[]
}

export interface Brand {
  id: number
  name: string
  slug: string
}

export interface ImageRef {
  url: string
  alt: string
}

export interface CategoryRef {
  id: number
  name: string
  slug: string
}

export interface Category extends CategoryRef {
  product_count: number // active products only
  seo_title: string // may be ""
  seo_description: string // may be ""
}

export interface ProductListItem {
  id: number
  name: string
  slug: string // Persian, decoded; URL-encode when putting in a path
  price: number // regular price, toman
  sale_price: number | null // set only while on sale; always < price
  final_price: number // what the customer pays = sale_price ?? price
  in_stock: boolean
  brand: Brand | null
  image: ImageRef | null // first image
}

export interface ProductDetail extends ProductListItem {
  sku: string
  barcode: string
  short_description: string // trusted HTML
  description: string // trusted HTML
  weight_grams: number | null
  attributes: { name: string; value: string }[]
  images: ImageRef[]
  categories: CategoryRef[]
  seo_title: string
  seo_description: string
  updated_at: string // ISO 8601 UTC
}

export interface CartProblem {
  code: 'unavailable' | 'out_of_stock' | 'insufficient_stock' | 'price_changed'
  message: string // Persian, safe to show
}

export interface CartLine {
  product: number
  name: string | null // null when the product is unavailable
  slug: string | null
  image: ImageRef | null
  unit_price: number | null // current price (final_price); null when unavailable
  quantity: number // as sent
  line_total: number | null
  max_quantity: number // how many can be bought now (0 when out of stock / unavailable), capped at 99
  problems: CartProblem[]
}

export interface CartValidation {
  items: CartLine[] // same order as the request
  subtotal: number // lines that exist and are in stock, at the requested quantity
  has_problems: boolean
}
