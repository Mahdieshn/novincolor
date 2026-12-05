# Frontend Developer Guide

For a developer who has never seen this project and has to build the storefront without asking anyone how the backend works.

**Where things are written down**

| Need | File |
| --- | --- |
| Run everything locally | [README](../README.md) |
| How the frontend talks to the backend, rules, live endpoints, pages to build | this file |
| Endpoints that are **not built yet** (checkout, payment, orders), with agreed draft shapes | [API_DRAFTS.md](API_DRAFTS.md) |
| Machine-readable schema of the **live** API (generate TypeScript types from it) | [openapi.yaml](openapi.yaml), or Swagger UI at `http://localhost:3000/api/docs/` |
| What changed in the API since you last looked | [API_CHANGELOG.md](API_CHANGELOG.md) |

If this guide and the running API ever disagree, the running API wins; please report it so the guide gets fixed.

---

## 1. What you are building

An online store for car paint and polish products, replacing a WordPress/WooCommerce shop. Customers are Persian speakers on phones and desktops.

- **Persian, right-to-left.** Prices are in **toman**.
- **Server-side rendered (SSR)** with Nuxt 4 / Vue 3 / TypeScript, because Google must see product pages and the old site's SEO must be preserved.
- A single backend (Django) exposes a JSON API under `/api/`. The frontend never touches the database or the admin.
- About 280 products, 6 categories, 12 brands. Every product is a standalone item: **no variants, no option pickers**, no product bundles.
- Customers may buy **as guests**. Logging in is by phone number and a one-time code (no passwords for customers).
- Payment is through Iranian bank gateways (redirect to the bank and back). Not built yet, see [API_DRAFTS.md](API_DRAFTS.md).

The admin panel is a separate project; ignore it.

## 2. First 15 minutes

1. Follow the [README](../README.md): clone, set up the backend, `migrate`, then **`python manage.py seed_demo`** to get 12 fake products with images, install the frontend, start both servers.
2. Open `http://localhost:3000` (never `127.0.0.1`, never port 8000).
3. Open `http://localhost:3000/api/docs/` and try `GET /api/products/` in Swagger UI.
4. Read sections 3 to 6 below.
5. Sign in on `/login`: enter any `09xxxxxxxxx`; the code is printed in the **terminal running Django**.

The frontend already contains a working login page, account page, auth composable, route guard and the dev proxy. Use them as the reference for your own code.

---

## 3. How the frontend reaches the backend

```
Browser ──► Nuxt :3000 ──► server/middleware/django-proxy.ts ──► Django :8000
```

- Everything is served from **one origin**. In development that is `http://localhost:3000`; Nuxt forwards `/api/`, `/admin/`, `/static/` and `/media/` to Django. In production Nginx does the same split and everything else goes to Nuxt.
- Therefore **always call relative URLs**: `/api/products/`. Never write `http://localhost:8000/...` or any host or port. The same code then works locally and in production, and CORS never comes into play.
- Use `localhost`, not `127.0.0.1`: cookies and CSRF are bound to the origin.
- Django's address for **server-side** calls is `runtimeConfig.apiBase` in [nuxt.config.ts](../frontend/nuxt.config.ts) (default `http://127.0.0.1:8000`; override with the `NUXT_API_BASE` environment variable).
- The proxy deliberately **does not follow redirects** (`redirect: 'manual'`) so that `Set-Cookie` reaches the browser. Do not replace it with Nuxt `routeRules` proxying; that silently loses the session cookie.
- `502 Bad Gateway` or `ECONNREFUSED 127.0.0.1:8000` means Django is not running.

## 4. API conventions

| Topic | Rule |
| --- | --- |
| URLs | All under `/api/`, **with a trailing slash**: `/api/products/`. Without it Django redirects, and a redirect loses a POST body. |
| Format | JSON in and out (`Content-Type: application/json`). Field names are `snake_case`. |
| Money | **Integer toman**, e.g. `4990000`. Never floats or strings. This is the project's one official unit: every price, total and fee in the API is toman, and you never convert to rial. Formatting for display is the frontend's job. (The backend converts to rial only inside bank adapters, in `backend/core/money.py`.) |
| Dates | ISO 8601 in UTC, e.g. `2026-11-13T12:37:58.365201Z`. Convert to Jalali/local on the frontend. |
| Phone numbers | Any common format is accepted on input (`0912...`, `+98912...`, Persian digits). Always returned as `09xxxxxxxxx`. |
| Images | Relative paths such as `/media/products/2026/11/x.jpg`, already percent-encoded. Use as-is in `src`. |
| Pagination | `{ "count", "next", "previous", "results" }`. `next` and `previous` are **relative links** (`/api/products/?page=2`) or `null`. Prefer building the query yourself from a page number. |
| Page size | `?page_size=` (default 24, max 100). A page past the end is `404`. |
| Booleans in queries | `in_stock=1` or `true`. |
| Language | Every message the API sends is Persian and safe to show to users, **except** CSRF failures (see section 8). |

### Error shapes

| Status | Body | Meaning |
| --- | --- | --- |
| `400` | `{"phone": ["شماره موبایل معتبر نیست."]}` | Field errors: object of field name to list of messages |
| `400` | `{"detail": "کد واردشده نادرست یا منقضی شده است."}` | General error |
| `401` | `{"detail": "اطلاعات برای اعتبارسنجی ارسال نشده است."}` | Not signed in |
| `403` | `{"detail": "CSRF Failed: CSRF cookie not set."}` | Missing or stale CSRF token |
| `403` | `{"detail": "این حساب غیرفعال است."}` | Account disabled |
| `404` | `{"detail": "یافت نشد."}` | Unknown (or inactive) resource, or a page past the end |
| `429` | `{"detail": "...", "retry_after": 42}` plus header `Retry-After` | Rate limited; show `retry_after` seconds |
| `502` | HTML from the proxy | Django is down |

`toApiError(error)` in [useAuth.ts](../frontend/app/composables/useAuth.ts) turns a failed `$fetch` into `{ message, retryAfter? }` using exactly these shapes. Use it for every error shown to a user.

---

## 5. Authentication and CSRF

- **Session cookie** `sessionid` (HttpOnly, 30 days). There is no JWT; do not store tokens in `localStorage`. JavaScript cannot read the session cookie and does not need to.
- **CSRF**: every `POST`/`PATCH`/`DELETE`, **including for anonymous visitors** (login, guest checkout), must send the value of the `csrftoken` cookie in the header `X-CSRFToken`. Get the cookie with `GET /api/auth/csrf/`. The helper `api()` in `useAuth` does all of this; use it, do not hand-roll headers.
- Login is **phone + one-time code (OTP)** only. A phone number with no account gets one at its first successful login (`created: true` in the response).
- OTP rules (enforced by the backend, shown by the frontend): 6 digits, valid 2 minutes, 5 wrong attempts then the code is dead, at least 60 seconds between sends, hourly caps per phone and per IP.
- In development the code is printed in the Django terminal. In production it is sent by SMS.

```
 GET  /api/auth/csrf/            -> sets csrftoken cookie
 POST /api/auth/otp/request/     {phone}        -> {cooldown: 60}
 POST /api/auth/otp/verify/      {phone, code}  -> {user, created}  + sets sessionid cookie
 GET  /api/auth/me/              -> user  (401 when signed out)
 POST /api/auth/logout/          -> 204
```

### Guest checkout (an important business rule)

Guests can buy without logging in. At checkout they type name and phone, and the backend creates or finds an **unverified** customer for that phone. **Typing a phone number is never proof of identity**, so:

- Never show order history for a phone just because it was typed into a form. Order history, addresses and profile exist only for a real session (after OTP).
- A guest sees their order result through a short-lived token returned at checkout (see "Checkout and orders" below), not through their phone number.
- After a guest purchase, offer "sign in to track your orders", which goes through the normal OTP flow.

### Using the user in the UI

- `useAuth().user` is shared state, filled on the server during SSR by [plugins/auth.ts](../frontend/app/plugins/auth.ts), so the first paint already knows who is signed in.
- Protect a page with `definePageMeta({ middleware: 'auth' })`; anonymous visitors go to `/login?redirect=<path>`.
- `user.is_staff` may show or hide UI, but **never rely on it for security**; the backend enforces all access.

---

## 6. Making API calls: three patterns

**A. Public data that search engines must see** (categories, product lists, product pages): `useFetch` / `useAsyncData`. It runs during SSR so the HTML already contains the content. No cookies needed.

```ts
const route = useRoute()
const { data: product, error } = await useFetch<ProductDetail>(
  () => `/api/products/${encodeURIComponent(String(route.params.slug))}/`,
)
if (error.value?.statusCode === 404) {
  throw createError({ statusCode: 404, statusMessage: 'محصول پیدا نشد', fatal: true })
}
```

Throw a real 404 so the server answers with status 404 (important for SEO), not a 200 page that says "not found".

**B. Data that depends on the signed-in user, read during SSR** (orders, profile). Plain server-side `$fetch` does not carry the browser's cookies, so Django would treat the visitor as anonymous. Use `useRequestFetch`:

```ts
const requestFetch = useRequestFetch()   // forwards the browser's cookies to Django
const { data: orders } = await useAsyncData('orders', () => requestFetch('/api/orders/'))
```

**C. Writes from the browser** (POST/PATCH/DELETE): `api()` from `useAuth`, which adds the CSRF header and fetches the CSRF cookie if missing.

```ts
const { api } = useAuth()
await api('/api/auth/me/', { method: 'PATCH', body: { first_name: 'علی' } })
```

`api()` currently lives inside `useAuth.ts` and is not exported on its own. When a second composable needs it (cart/checkout), move it to `app/composables/useApi.ts` and import it from both places.

---

## 7. Live API reference

Everything in this section exists and is tested. Examples are real responses (long HTML shortened).

### TypeScript types

Put these in `frontend/app/types/api.ts`. (You can also generate them from `docs/openapi.yaml` with `npx openapi-typescript docs/openapi.yaml -o app/types/openapi.d.ts`.)

```ts
export interface Paginated<T> {
  count: number
  next: string | null        // relative link, or null
  previous: string | null
  results: T[]
}

export interface Brand { id: number; name: string; slug: string }
export interface ImageRef { url: string; alt: string }
export interface CategoryRef { id: number; name: string; slug: string }

export interface Category extends CategoryRef {
  product_count: number      // active products only
  seo_title: string          // may be ""
  seo_description: string    // may be ""
}

export interface ProductListItem {
  id: number
  name: string
  slug: string               // Persian, decoded; URL-encode when putting in a path
  price: number              // regular price, toman
  sale_price: number | null  // set only while on sale; always < price
  final_price: number        // what the customer pays = sale_price ?? price
  in_stock: boolean
  brand: Brand | null
  image: ImageRef | null     // first image
}

export interface ProductDetail extends ProductListItem {
  sku: string                // may be ""
  barcode: string            // may be ""
  short_description: string  // trusted HTML
  description: string        // trusted HTML
  weight_grams: number | null
  attributes: { name: string; value: string }[]   // ordered spec table, may be empty
  images: ImageRef[]         // all images, ordered
  categories: CategoryRef[]
  seo_title: string          // never empty: falls back to the product name
  seo_description: string    // may be ""
  updated_at: string         // ISO 8601 UTC
}

export interface CartProblem {
  code: 'unavailable' | 'out_of_stock' | 'insufficient_stock' | 'price_changed'
  message: string            // Persian, safe to show
}

export interface CartLine {
  product: number
  name: string | null        // null when the product is unavailable
  slug: string | null
  image: ImageRef | null
  unit_price: number | null  // current price (final_price); null when unavailable
  quantity: number           // as you sent it
  line_total: number | null  // unit_price * quantity; null when unavailable
  max_quantity: number       // how many can be bought now (0 when out of stock / unavailable), capped at 99
  problems: CartProblem[]
}

export interface CartValidation {
  items: CartLine[]          // same order as the request
  subtotal: number           // lines that exist and are in stock, at the requested quantity
  has_problems: boolean
}

export type OrderStatus =
  | 'pending_payment'  // created, not paid (or payment failed; can retry)
  | 'paid'
  | 'processing'
  | 'shipped'
  | 'cancelled'

export interface OrderItem {
  product: number | null     // null if the product was deleted later
  name: string               // snapshot at purchase time
  slug: string | null
  image: ImageRef | null
  unit_price: number
  quantity: number
  line_total: number
}

export interface OrderSummary {
  number: string             // "K3J9XQ2M"
  status: OrderStatus
  status_label: string       // Persian text, show as is
  created_at: string
  total: number
  items_count: number        // sum of quantities
}

export interface OrderDetail extends OrderSummary {
  paid_at: string | null
  tracking_code: string      // postal tracking code once shipped, else ""
  subtotal: number
  shipping_cost: number
  items: OrderItem[]
  // Only for the signed-in owner (absent when read with an access token):
  customer?: { first_name: string; last_name: string; phone: string }
  shipping?: { province: string; city: string; address: string; postal_code: string } // names; postal_code may be ""
  note?: string
  payment?: { gateway: string; reference: string } | null
}

export interface CheckoutRequest {
  items: { product: number; quantity: number; price?: number }[]
  customer: { first_name: string; last_name: string; phone?: string } // phone required for guests, ignored when signed in
  shipping: { province: number; city: number; address: string; postal_code?: string } // ids from GET /api/provinces/
  note?: string
}

export interface AuthUser {
  id: number
  phone: string              // 09xxxxxxxxx
  first_name: string         // may be ""
  last_name: string          // may be ""
  email: string              // may be ""
  is_staff: boolean
}
```

### Health

`GET /api/health/` returns `200 {"status": "ok"}`.

### Catalog (public, read-only, no CSRF, no login)

Only **active** products appear. An inactive product is `404`. Exact stock is never exposed, only `in_stock`.

#### `GET /api/categories/`

Not paginated. Order is the admin-defined order.

```json
[
  { "id": 8, "name": "مواد نظافت و نگهداری خودرو", "slug": "maintenance",
    "product_count": 74, "seo_title": "", "seo_description": "" },
  { "id": 12, "name": "اسپری رنگ", "slug": "color-spray",
    "product_count": 58, "seo_title": "", "seo_description": "" }
]
```

#### `GET /api/brands/`

Not paginated, sorted by name.

```json
[ { "id": 13, "name": "منزرنا", "slug": "منزرنا" } ]
```

#### `GET /api/products/`

Paginated list of `ProductListItem`.

| Param | Meaning |
| --- | --- |
| `category=<slug>` | Only products in this category. **Repeatable**: `?category=a&category=b` returns products in **any** of them (each product once) |
| `brand=<slug>` | Only this brand. **Repeatable** the same way: `?brand=a&brand=b` returns products of any of them |
| `q=<text>` | Search in product name and brand name, or an exact SKU |
| `in_stock=1` | Only products with stock |
| `min_price`, `max_price` | Integer toman, compared with `final_price` |
| `ordering` | `default` (admin-defined), `newest`, `price`, `-price` |
| `page`, `page_size` | Pagination (page size default 24, max 100) |

Different filters combine (AND); several values of the same filter (`category`, `brand`) are OR-ed. Empty values are ignored and at most 50 values per filter are read. A bad value returns `400`, e.g. `?ordering=x` gives `{"ordering": "یکی از default, newest, price, -price"}` and `?min_price=abc` gives `{"min_price": "عدد صحیح وارد کنید."}`.

```json
{
  "count": 258,
  "next": "/api/products/?page=2&page_size=2",
  "previous": null,
  "results": [
    {
      "id": 556,
      "name": "ست واکس لاستیک و سپر",
      "slug": "ست-واکس-لاستیک-و-سپر",
      "price": 649000,
      "sale_price": null,
      "final_price": 649000,
      "in_stock": true,
      "brand": { "id": 23, "name": "تیراکس", "slug": "تیراکس" },
      "image": { "url": "/media/products/2026/11/%D9%84%D8%A7.jpg", "alt": "ست واکس لاستیک و سپر" }
    }
  ]
}
```

#### `GET /api/products/<slug>/`

One `ProductDetail`. URL-encode the slug (`encodeURIComponent`). Unknown or inactive: `404`.

```json
{
  "id": 396,
  "name": "اسپری رنگ آکریلیک خاکستری سنگی رال 7015 کلوریوم",
  "slug": "اسپری-رنگ-آکریلیک-خاکستری-سنگی-رال-7015-کل",
  "price": 720000,
  "sale_price": 470000,
  "final_price": 470000,
  "in_stock": true,
  "brand": null,
  "image": { "url": "/media/products/2026/11/7015.jpg", "alt": "..." },
  "sku": "nc- CO7015",
  "barcode": "",
  "short_description": "<strong>ساخت ترکیه -</strong>...",
  "description": "<strong>اسپری رنگ آکریلیک ...</strong>...",
  "weight_grams": 425,
  "attributes": [ { "name": "رایحه", "value": "سیب" } ],
  "images": [ { "url": "/media/products/2026/11/7015.jpg", "alt": "..." } ],
  "categories": [ { "id": 12, "name": "اسپری رنگ", "slug": "color-spray" } ],
  "seo_title": "اسپری رنگ آکریلیک خاکستری سنگی رال 7015 کلوریوم",
  "seo_description": "",
  "updated_at": "2026-11-13T12:37:58.365201Z"
}
```

Display rules:

- Show `final_price`. Show `price` struck through only when `sale_price !== null`.
- `in_stock: false`: show "ناموجود", disable add-to-cart.
- Cart rule: **the cart lives on the client, the server recomputes every price**. Never trust a price you stored in the cart at payment time; always call `POST /api/cart/validate/` first (section 7).
- `description` and `short_description` are HTML written by the shop owner (imported from WordPress). Render with `v-html` inside a styled container; it contains `<strong>`, lists, links and occasionally images. It is trusted content, never put user-supplied text through `v-html`.
- `attributes` is an ordered list for a "مشخصات" table. Names are free text.
- `images[0]` is the main image. Always give `<img>` explicit `width`/`height` (or an aspect-ratio box) to avoid layout shift.

### Cart validation (public, stateless)

The cart lives in the browser (for example `localStorage`) as a list of `{ product, quantity }`. The server stores nothing; it only tells you what is really true right now. Call it when the cart page opens, when quantities change, and right before checkout.

#### `POST /api/cart/validate/` (CSRF, anonymous allowed)

Request (`price` is optional: the unit price the shopper last saw, in toman):

```json
{ "items": [ { "product": 556, "quantity": 2, "price": 649000 } ] }
```

Response `200` whenever the body is well-formed. Problems are reported per line; the server **never changes quantities itself**, the UI decides:

```json
{
  "items": [
    { "product": 556, "name": "ست واکس لاستیک و سپر", "slug": "ست-واکس-لاستیک-و-سپر",
      "image": { "url": "/media/products/2026/11/x.jpg", "alt": "..." },
      "unit_price": 649000, "quantity": 2, "line_total": 1298000,
      "max_quantity": 10, "problems": [] },
    { "product": 498, "name": "دستمال میکروفایبر نانو 40*40", "slug": "...", "image": { "...": "..." },
      "unit_price": 262000, "quantity": 1, "line_total": 262000, "max_quantity": 0,
      "problems": [ { "code": "out_of_stock", "message": "این محصول ناموجود است." } ] },
    { "product": 99999, "name": null, "slug": null, "image": null,
      "unit_price": null, "quantity": 1, "line_total": null, "max_quantity": 0,
      "problems": [ { "code": "unavailable", "message": "این محصول دیگر در دسترس نیست." } ] }
  ],
  "subtotal": 1298000,
  "has_problems": true
}
```

| `code` | Meaning | What the UI does |
| --- | --- | --- |
| `unavailable` | Product does not exist or is inactive (all details are `null`) | Remove the line and tell the shopper |
| `out_of_stock` | `max_quantity` is 0 | Remove or grey out the line; block checkout |
| `insufficient_stock` | `quantity` is more than `max_quantity` | Lower the quantity to `max_quantity` and tell the shopper |
| `price_changed` | The `price` you sent differs; `unit_price` is the new price | Show the new price and ask the shopper to confirm |

A line can have more than one problem (for example `insufficient_stock` and `price_changed`). `subtotal` counts lines that exist and have stock at the **requested** quantity, so fix `insufficient_stock` lines before showing it as a final total. Checkout must be blocked while any line is `unavailable`, `out_of_stock` or `insufficient_stock`.

`400` for a malformed body (messages in Persian, per field): empty `items`, more than 50 lines, `quantity` outside 1..99, the same product twice, unknown field types.

### Checkout and orders

#### `POST /api/checkout/` (CSRF, anonymous allowed)

Creates an order from the cart. The server recomputes every price and **reserves the stock immediately**. Send the same `items` you send to `cart/validate/`, including `price` (the unit price the shopper saw), so a stale price is caught instead of silently charged.

```json
{
  "items": [ { "product": 396, "quantity": 2, "price": 920000 } ],
  "customer": { "first_name": "علی", "last_name": "رضایی", "phone": "09123456789" },
  "shipping": { "province": 8, "city": 112, "address": "خیابان ...", "postal_code": "1234567890" },
  "note": ""
}
```

- Signed in: the order belongs to the session user; `customer.phone` is ignored (the account phone is used). Names are still required.
- Guest: `customer.phone` is required. The order is attached to an **unverified** account for that number. This gives the guest no access to anyone's history.
- `shipping.province` and `shipping.city` are ids from `GET /api/provinces/` (every province with its `cities: [{id, name}]`). The city must belong to the province. The order response returns their names as text.
- `shipping.postal_code` is optional (omit it or send `""`); if sent it must be 10 digits.
- Persian digits are accepted in `phone` and `postal_code`; the server normalises them.
- `recipient` is optional: send `{ "first_name", "last_name", "phone" }` only when the parcel goes to someone other than the customer (the "deliver to someone else" checkbox). All three are required then; omit the key otherwise. The order response returns it as `recipient` (or `null`), for the owner only.
- Saved addresses (signed in only): `GET/POST /api/auth/addresses/` and `GET/PATCH/DELETE /api/auth/addresses/<id>/` with `{province, city, address, postal_code}` (ids, like `shipping`); responses add `province_name` and `city_name`. At most 10 per user. Checkout does not take an address id: copy the chosen address into `shipping`, so an order never changes when an address is edited or deleted.

`201`:

```json
{ "order": { "...": "OrderDetail with customer, shipping, note, payment" }, "access_token": "k3J9..." }
```

`access_token` is shown **once** and is valid for 24 hours. Keep it in memory or `sessionStorage` (never a cookie, never the URL of a page that gets indexed) until payment finishes. It lets you read this one order with `GET /api/orders/<number>/?token=...`.

Errors:

- `400` field errors, same shape as everywhere: `{"customer": {"phone": ["شماره موبایل معتبر نیست."]}}`, `{"shipping": {"postal_code": ["کد پستی باید ۱۰ رقم باشد."]}}`.
- `400` cart problems: `{"items": [ { "product": 396, "code": "out_of_stock", "message": "..." } ]}`. Codes are the ones from cart validation (`unavailable`, `out_of_stock`, `insufficient_stock`, `price_changed`), and **any** problem blocks the order, including `price_changed`. Nothing is created and no stock is taken. Re-run `cart/validate/` and show its result.
- `429` too many orders (20 per hour per IP, 10 per hour per phone). Show the Persian `detail`.

Shipping is free for now (`shipping_cost: 0`), but always display `shipping_cost` and `total` from the response; the rule will change without a contract change.

#### `GET /api/orders/` (signed in)

Paginated `OrderSummary`, newest first. `401` when signed out (a guest token does not work here).

#### `GET /api/orders/<number>/`

- Signed in as the owner: full `OrderDetail`.
- `?token=<access_token>`: `OrderDetail` without `customer`, `shipping`, `note`, `payment`.
- Anything else, including an expired token and another user's order: `404` (never `403`).

#### `GET /api/payments/gateways/`

Returns the currently active gateways as a public array of `{code, label}` objects. An empty array means online payment is unavailable. Use this list for the checkout UI.

On production, the configured account can additionally receive the private `dev` simulator with `manual_only: true`. Offer it as an explicit choice. Django excludes it from automatic assignment and only accepts it for pending orders owned by that signed-in account. The simulation page shows success and failure outcomes and leaves payment records and order status unchanged.

#### `POST /api/orders/<number>/pay/` (CSRF)

Start paying an order. Send `gateway` to select an active bank explicitly, or omit it to let Django assign a gateway in round-robin order. Automatic retries reuse the order's assignment while the gateway is active. Guests must send `access_token` in the body. Signed-in owners use their session.

`200`:

```json
{ "method": "POST", "url": "https://bank.example/pay", "fields": { "Token": "abc123" } }
```

Banks differ, so handle the generic form:

- `method: "GET"`: `window.location.href = url` (`fields` is empty).
- `method: "POST"`: build a hidden `<form method="POST" action="url">` with one hidden input per entry in `fields`, and submit it.

- `400` for an unknown or disabled gateway.
- `404` for an unknown order or missing access.
- `409` when the order is already paid or cancelled.
- `502` when the bank is unreachable. Show the Persian `detail` and allow a retry.
- `503` when automatic payment is requested and no gateway is active.

**The return trip is not an API call.** The bank sends the browser to the backend (`/api/payments/callback/<gateway>/`), which verifies the payment with the bank, updates the order and redirects to the frontend:

```
/payment/result?order=K3J9XQ2M&status=success&token=k3J9...
/payment/result?status=failed                      (no order known)
```

Rules for the `/payment/result` page:

- `status` is **only a hint** for the first paint. Read the truth from `GET /api/orders/<number>/?token=...` and show that (`status: "paid"` means success).
- The `token` in this URL is a **new** access token (24 hours) and **replaces the one from checkout**, which stops working. Replace what you keep in `sessionStorage` with it, then remove it from the address bar (`history.replaceState`) so it is not shared or logged further.
- A failed payment leaves the order `pending_payment`. Offer "try again" and call `pay/` again with the new token.
- Unpaid orders are cancelled automatically after about an hour and their stock is released; a retry then gets `409`.

**Developing without a bank:** with `DEBUG=True` the gateway `"dev"` returns `{method: "GET", url: "/api/payments/dev-bank/?..."}`. That page is a fake bank with "success" and "failure" links that go through the real callback. It does not exist in production.

### Auth (`/api/auth/`)

"CSRF" means the `X-CSRFToken` header is required (`api()` adds it).

#### `GET /api/auth/csrf/`
Sets the `csrftoken` cookie. `200 {"channels": ["console"]}` (the list is the delivery channels available for login codes; today one value).

#### `POST /api/auth/otp/request/` (CSRF)
Request `{ "phone": "09123456789" }`. An optional `channel` exists for future delivery methods; omit it.

- `200 {"cooldown": 60}`: code sent; the user may request another one after `cooldown` seconds.
- `400 {"phone": ["شماره موبایل معتبر نیست."]}`
- `400 {"detail": "ارسال کد با مشکل روبه‌رو شد. دوباره تلاش کنید."}`: delivery failed.
- `429 {"detail": "تعداد درخواست‌ها زیاد است. کمی بعد دوباره تلاش کنید.", "retry_after": 42}`

The response never reveals whether the number already has an account.

#### `POST /api/auth/otp/verify/` (CSRF)
Request `{ "phone": "09123456789", "code": "123456" }` (Persian digits in `code` are accepted).

- `200 {"user": AuthUser, "created": false}` and the `sessionid` cookie is set. `created: true` means a brand-new account.
- `400 {"detail": "کد واردشده نادرست یا منقضی شده است."}`: wrong, expired or exhausted.
- `403 {"detail": "این حساب غیرفعال است."}`

#### `GET /api/auth/me/`
`200 AuthUser`, or `401` when signed out.

#### `PATCH /api/auth/me/` (CSRF, signed in)
Any of `first_name`, `last_name`, `email`. `200` returns the updated `AuthUser`. `400` carries field errors. The phone number cannot be changed.

#### `POST /api/auth/logout/` (CSRF, signed in)
`204`, no body.

---

## 8. Handling errors in the UI

| Situation | What the frontend does |
| --- | --- |
| `400` with field errors | Show each message under its field |
| `400` with `detail` | Show it as a form-level message |
| `401` on an `auth` page | Clear `useAuth().user`, redirect to `/login?redirect=<current path>` |
| `403` whose `detail` starts with `CSRF Failed` | The CSRF cookie is missing or stale (expired session, cleared cookies). Fetch `/api/auth/csrf/` again and retry the request **once**; if it fails again, show "لطفاً صفحه را رفرش کنید" |
| `403` otherwise | Show `detail` |
| `404` on a page route | `throw createError({ statusCode: 404, fatal: true })` so SSR returns a real 404 |
| `429` | Show `detail` and a countdown from `retry_after`; disable the button until it ends |
| Network failure or `502` | Generic "خطا در ارتباط با سرور" with a retry button |

Never show raw exception text, stack traces or English API messages (except CSRF, which you replace as above).

---

## 9. Pages to build

The homepage loads editable content with `useHomepage()` from `GET /api/homepage/`:
`{seo_title, seo_description, sections: [{key, eyebrow, title, description, link_label, link_url, secondary_link_label, secondary_link_url, note, caption, items: [{id, title, accent, eyebrow, description, badge, caption, note, link_label, link_url, image, image_alt, icon, steps: [{id, title, description, link_url}]}]}]}`.
Section keys are `hero`, `benefits`, `categories`, `newest`, `collections`, `routine`, `brands`, `journal`, `faq`, `consultation`. Disabled sections/items are omitted; items and steps are returned in display order. `image` is an uploaded media URL or `null`. Links are validated internal storefront paths. Treat copy as plain text (never HTML). Product, category, brand and post cards continue to use their catalog APIs. A content-fetch failure returns a temporary unavailable page instead of stale hard-coded marketing copy.
Run `python manage.py migrate` when deploying; the pages migrations install the initial editable content and copy the bundled bootstrap images into media storage. Preserve `MEDIA_ROOT` and serve `/media/` through the existing media configuration. Owner image replacements are stored there and immediately reflected on the next page load.

| Page | Route (Nuxt file) | Data | Notes |
| --- | --- | --- | --- |
| Home | `/` (`pages/index.vue`) | categories, newest or featured products | SSR |
| Category | `/product-category/<slug>` (`pages/product-category/[slug].vue`) | `/api/products/?category=<slug>` + filters | SSR, paginated, filters kept in the query string |
| Product | `/product/<slug>` (`pages/product/[slug].vue`) | `/api/products/<slug>/` | SSR, 404 handling, JSON-LD |
| Search | `/search?q=` | `/api/products/?q=` | SSR |
| Cart | `/cart` | client state + `POST /api/cart/validate/` | not indexed |
| Checkout | `/checkout` | checkout endpoint | guest or signed in, not indexed |
| Payment result | `/payment/result` | order status | not indexed |
| Login | `/login` | auth | done |
| Account | `/account`, `/account/orders`, `/account/orders/<number>` | auth, orders | `middleware: 'auth'`; profile done |
| Static pages | about, contact, rules | content TBD | |

`/product/<slug>` and `/product-category/<slug>` **are the old WordPress URLs and must not change**; Google already knows them. Slugs are Persian and arrive percent-encoded from the browser; Vue Router decodes `route.params.slug` for you. Canonical page URLs have **no trailing slash**; the old form with a slash will be redirected by Nginx.

Build order that unblocks you the most: layout and header with categories, product list with filters, product page, then cart (client only), then checkout and orders as the backend delivers them.

## 10. SEO requirements

- Public pages are SSR with a unique `<title>` and meta description. Use `useSeoMeta` / `useHead`.
- Product page: title from `seo_title`; description from `seo_description`, or when empty a plain-text excerpt (about 160 characters) of `short_description` with the HTML stripped. Add `<link rel="canonical">`, Open Graph tags with `images[0]`, and **Product JSON-LD** (`name`, `image`, `sku`, `brand`, `offers` with `price` = `final_price`, `availability` from `in_stock`). The currency value is an **open decision**: ISO 4217 has no toman, so the options are `IRR` with the price multiplied by 10, or omitting `priceCurrency`; confirm with the project owner before shipping.
- Category page: title from `seo_title`, falling back to `name`.
- Cart, checkout, login, account and payment pages: `<meta name="robots" content="noindex">`.
- Provide `robots.txt` and a sitemap generated from the API (loop `/api/products/?page_size=100` pages and `/api/categories/`). Treat the Persian slugs correctly (encode in the sitemap URLs).
- Heading structure: exactly one `<h1>` per page, the product or category name.
- Performance: lazy-load below-the-fold images, give images dimensions, avoid shipping large client bundles for catalog pages.

## 11. UI and language rules

- `<html lang="fa" dir="rtl">` is set in [app.vue](../frontend/app/app.vue). Use CSS logical properties (`margin-inline-start`, `padding-inline-end`, `text-align: start`) instead of left/right.
- Keep phone numbers, codes, SKUs and emails in LTR: wrap in `<bdi dir="ltr">` and set `dir="ltr"` on those inputs.
- Show prices with Persian digits and thousands separators, followed by "تومان": `new Intl.NumberFormat('fa-IR').format(price)`. Send plain numbers to the API; if you accept typed numbers, convert Persian digits to Latin first.
- Dates: show in Jalali (`Intl.DateTimeFormat('fa-IR-u-ca-persian')`).
- All user-facing text is Persian. Keep strings in one place so they are easy to change.
- Accessibility: labels on inputs, `role="alert"` on error text, focus management after errors, keyboard-usable controls.
- The current CSS is a minimal placeholder; there is no design system or design file yet. Ask the project owner for the visual direction before investing in styling.

## 12. Security rules for the frontend

- Never put a secret, key or password in frontend code or `runtimeConfig.public`.
- Never build HTML from user input; `v-html` only for `description` / `short_description`.
- Redirect targets taken from the URL (`?redirect=`) must be validated to start with a single `/` (see `safeRedirect` in [login.vue](../frontend/app/pages/login.vue)).
- Do not log OTP codes, phone numbers or user objects to analytics or error trackers.
- Don't ask for anything the API doesn't need (national ID, card numbers). Payment details are only ever entered on the bank's own page.
- Do not call the Django admin or any `/admin/` URL from the storefront.

## 13. Code layout and how to add things

```
frontend/
├─ nuxt.config.ts                       SSR on, runtimeConfig.apiBase
├─ server/middleware/django-proxy.ts    dev proxy to Django (/api, /admin, /static, /media)
└─ app/
   ├─ app.vue                           layout, header, RTL, base CSS
   ├─ plugins/auth.ts                   loads the signed-in user on the server
   ├─ middleware/auth.ts                route guard for signed-in-only pages
   ├─ composables/useAuth.ts            auth API + CSRF helper + toApiError
   ├─ pages/                            index, login, account/
   └─ types/api.ts                      (create) the TypeScript types from section 7
```

Conventions to keep: one composable per API area (`useCatalog`, `useCart`, `useOrders`), types in `app/types`, no API URLs scattered in components (keep them in composables), and no hard-coded hosts.

To add an endpoint call: write the type, add a function to the matching composable, pick pattern A, B or C from section 6, handle errors per section 8.

## 14. Production notes (frontend side)

- `npm run build` creates `.output/`; `node .output/server/index.mjs` serves on port 3000. On the server it runs under systemd behind Nginx; Nginx also serves `/api/ /admin/ /static/ /media/` from Django. Neither 3000 nor 8000 is ever public.
- Set `NUXT_API_BASE` to Django's local address (`http://127.0.0.1:8000`) in the Nuxt service environment.
- The server has 2 GB of RAM and no Docker. Keep dependencies light and avoid memory-heavy SSR work.
- In production the page and the API share one origin (HTTPS), so cookies are `Secure` and need no CORS configuration.

## 15. Working agreement

- The **contract** is: this guide + `openapi.yaml` + `API_DRAFTS.md`. The backend is built in the order in [PLAN.md](../PLAN.md); anything marked draft in `API_DRAFTS.md` may still change, but every change is recorded in [API_CHANGELOG.md](API_CHANGELOG.md) before it ships.
- Until a draft endpoint exists, build against a mock (a Nuxt server route or a simple local mock) that returns the documented shape, and put the mock in one place so it is trivial to delete.
- If you need a field or endpoint that does not exist, write it down (what screen needs it and why) and send it to the project owner; do not work around it by scraping or by calling Django internals.
- Report API behavior that contradicts these docs. Fixing the doc or the API is quick; silently working around it is not.

## 16. Troubleshooting

| Symptom | Cause / fix |
| --- | --- |
| `502`, `ECONNREFUSED :8000` | Django is not running. |
| Login "succeeds" but you land on the login page again, no error | The session cookie did not reach the browser: a proxy followed a redirect, or you are on `127.0.0.1`. Use `localhost:3000`. |
| `403 CSRF Failed` on a POST | Missing or stale CSRF cookie. Use `api()`; it fetches the cookie. Clear cookies for `localhost` if it persists. |
| No login code appears | Dev channel is `console`: the code is in the terminal running `runserver`. Make sure only one Django process listens on 8000, and that `.env` has `DEBUG=True` and `OTP_DEFAULT_CHANNEL=console`. |
| `429` | Rate limit. Show `retry_after`. |
| SSR renders "logged out" for a signed-in user | The user-specific fetch did not use `useRequestFetch`. |
| `404` on an endpoint that exists | Missing trailing slash. |
| Images 404 | Run `seed_demo` or `import_woocommerce --images`; the `/media/` proxy entry must be in `django-proxy.ts`. |
| Product page returns 200 with a "not found" message | You must `throw createError({ statusCode: 404, fatal: true })`. |
| Empty product list | The database has no data. Run `seed_demo`. |
