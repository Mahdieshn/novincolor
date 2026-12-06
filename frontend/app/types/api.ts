// Shapes of the live Django API. Source of truth: docs/FRONTEND_GUIDE.md section 7
// and docs/openapi.yaml. Money is integer toman.

export interface Paginated<T> {
  count: number
  next: string | null // relative link, or null
  previous: string | null
  results: T[]
  // Only on product searches (?q=). `corrected` is what typo correction gives (null if nothing is mistyped); searched unless ?exact=1.
  search?: { query: string; corrected: string | null }
}

export interface City {
  id: number
  name: string
}

export interface Province {
  id: number
  name: string
  cities: City[]
}

export interface Brand {
  id: number
  name: string
  slug: string
  image: string | null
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
  image: string | null
  icon: string
  icon_url: string | null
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

export type OrderStatus =
  | 'pending_payment' // created, not paid (or payment failed; can retry)
  | 'paid'
  | 'processing'
  | 'shipped'
  | 'cancelled'

export interface OrderItem {
  product: number | null // null if the product was deleted later
  name: string // snapshot at purchase time
  slug: string | null
  image: ImageRef | null
  unit_price: number
  quantity: number
  line_total: number
}

export interface OrderTracking {
  status: OrderStatus
  status_label: string // Persian text, show as is
}

export interface OrderSummary extends OrderTracking {
  number: string // "K3J9XQ2M"
  created_at: string
  total: number
  items_count: number // sum of quantities
}

export interface OrderListItem extends OrderSummary {
  items_preview: { name: string; image_url: string | null }[]
}

export interface Person {
  first_name: string
  last_name: string
  phone: string
}

export interface OrderDetail extends OrderSummary {
  paid_at: string | null
  tracking_code: string      // postal tracking code once shipped, else ""
  subtotal: number
  shipping_cost: number
  items: OrderItem[]
  // Only for the signed-in owner (absent when read with an access token):
  customer?: { first_name: string; last_name: string; phone: string }
  shipping?: { province: string; city: string; address: string; postal_code: string }
  recipient?: Person | null // someone else receives the parcel; null = the customer
  note?: string
  payment?: { gateway: string; reference: string } | null
}

export interface CheckoutRequest {
  items: { product: number; quantity: number; price?: number }[]
  customer: { first_name: string; last_name: string; phone?: string } // phone required for guests
  shipping: { province: number; city: number; address: string; postal_code?: string } // ids from /api/provinces/
  recipient?: Person // only when the order goes to someone else
  note?: string
}

// A delivery address the signed-in customer saved (/api/auth/addresses/).
export interface Address {
  id: number
  province: number
  province_name: string
  city: number
  city_name: string
  address: string
  postal_code: string
  created_at: string
}

export type AddressInput = { province: number; city: number; address: string; postal_code?: string }

export interface CheckoutResponse {
  order: OrderDetail
  access_token: string // shown once, valid 24 hours
}

export interface PaymentGateway {
  code: string
  label: string
  manual_only?: boolean
}

export interface PayResponse {
  method: 'GET' | 'POST'
  url: string
  fields: Record<string, string>
}

// Blog (GET /api/posts/, /api/posts/<slug>/, /api/post-categories/)
export interface PostCategory {
  id: number
  name: string
  slug: string
  post_count: number
  seo_title: string
  seo_description: string
}

export interface PostListItem {
  id: number
  title: string
  slug: string
  excerpt: string
  cover: ImageRef | null
  category: { id: number; name: string; slug: string } | null
  tags: { id: number; name: string; slug: string }[]
  author: string
  published_at: string
}

// `content` is HTML already cleaned by the server.
export interface PostDetail extends PostListItem {
  content: string
  seo_title: string
  seo_description: string
  updated_at: string
}

// GET /api/products/<slug>/comments/ and /api/posts/<slug>/comments/ (approved only; replies are one level deep).
export interface CommentReply {
  id: number
  author: string
  body: string
  created_at: string
}

export interface ProductComment extends CommentReply {
  replies: CommentReply[]
}
