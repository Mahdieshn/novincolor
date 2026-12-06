# API changelog

Newest first. Every change to a response shape, a URL, a parameter or a status code is listed here, and `openapi.yaml` is regenerated in the same commit. Entries are marked **breaking** when existing frontend code must change.

## 2026-12-06

- `POST /api/orders/<number>/cancel/` lets the signed-in owner or a guest with a valid `access_token` cancel an order awaiting payment and release its reserved stock. It returns updated order details and accepts retries of an already cancelled order. It returns `404` without access and `409` if the order has progressed. An unresolved payment attempt blocks cancellation for up to 60 minutes after it starts, and the `409` response includes the remaining time in seconds as `retry_after`.

## 2026-12-05

- The active gateway list can include a private `dev` simulator (`manual_only: true`) for the production account configured in `PAYMENT_DEV_USER_ID`. It is only selectable explicitly for that signed-in customer's own pending orders. Both simulated outcomes leave payment records and order status unchanged.
- `GET /api/payments/gateways/` returns the active gateway codes and their display labels. `POST /api/orders/<number>/pay/` accepts an optional `gateway`. Omit it for round-robin assignment, which remains stable for each order while its assigned gateway stays active. An automatic request with zero active gateways returns `503`. Explicit gateway requests work as before.

## 2026-11-18 (search)

- `GET /api/products/?q=` is now a real search. The text is Persian-normalised (ي/ی, ك/ک, Persian/Arabic/Latin digits, ZWNJ and extra spaces are equal), split into words, and **every word must match** somewhere in the product's name, brand, SKU, categories, short description, description or attribute values, in any order; «تمیزکننده» also finds «تمیز کننده». HTML in descriptions is ignored. While `q` is set and `ordering` is not given, results are ordered by relevance (exact SKU, then title matches, then description-only matches) instead of the admin order; an explicit `ordering` still wins. Before, `q` was one substring of the name/brand plus an exact SKU.
- New: `GET /api/search/suggest/?q=` returns `{products: ProductListItem[] (max 6), categories: {name, slug}[] (max 4), brands: {name, slug}[] (max 4)}` for the search box. Empty arrays when `q` is empty. Not paginated.
- Staff can give each product «کلمات مرتبط» (related words, e.g. «واکس» on a polish). Customers searching them find the product, ranked like a title match. Not part of any response.
- Typo tolerance for `GET /api/products/?q=`. A query word that occurs nowhere in the active catalogue is replaced by the closest catalogue word (weighted Damerau-Levenshtein: one missing/extra/wrong letter or a swapped pair; letters that sound alike such as ش/س count as half a mistake; words with digits and very short words are never guessed). Every response to a search now carries `search: {query, corrected}` (`corrected` is the text typo correction gives, or `null` when nothing is mistyped; the key is absent when there is no `q`). It is what gets searched unless the new parameter `exact=1` is sent, which searches `q` as typed (`corrected` is still returned, so the page can offer it). `GET /api/search/suggest/` adds `corrected` and uses the corrected words.

## 2026-11-18

- New: `GET /api/orders/active/` returns `{order: OrderSummary | null}`: the signed-in customer's newest order that is awaiting payment, paid, being prepared, or **shipped less than 3 days ago** (nothing tells us when the post office delivers, so a shipped order leaves "in progress" on its own). `401` when not signed in. Orders gain an internal `shipped_at` timestamp (set when an admin marks the order shipped; filled from the last update for orders shipped earlier); it is not part of any response.

## 2026-11-17

- `GET /api/categories/` adds `icon` (Lucide kebab-case name, empty when disabled) and `icon_url` (cached SVG media URL, or `null` when no file is available). The public endpoint never downloads icons. Staff enter any Lucide icon name in the category form; preview and form validation fetch that individual SVG from the official Lucide repository and reuse the local media file thereafter. Existing images retain priority over the main card icon.

## 2026-11-16

- New: `GET /api/homepage/` returns homepage SEO and active sections with editable copy, internal links, ordered active items, uploaded media URLs and ordered care-guide steps. Staff manage this through «تنظیمات صفحهٔ اول» and «بخش‌های صفحهٔ اول» in Django admin. The initial content and eight images are installed by pages migrations; future edits do not require a frontend deployment. Public writes are not allowed.

- New: saved delivery addresses for signed-in customers. `GET /api/auth/addresses/` (newest first), `POST /api/auth/addresses/` (`{province, city, address, postal_code?}`, max 10 per user, `400` beyond that), `GET/PATCH/DELETE /api/auth/addresses/<id>/` (someone else's address is a `404`). Responses add `province_name` and `city_name`. `401` when not signed in.
- New: `POST /api/checkout/` accepts an optional `recipient` `{first_name, last_name, phone}` for orders delivered to someone else, and `OrderDetail` (owner view) gains `recipient` (`null` when the customer receives it). Not breaking: omit `recipient` to keep the old behaviour.

## 2026-11-14

- New: `GET /api/pages/<slug>/` (`about`, `contact`, `faq`, `terms`, `privacy`) returns `{slug, title, intro, seo_title, description, sections: [{heading, paragraphs[], items[]}]}`, and `GET /api/contact/` returns `{phone{display,href}, mobile{display,href}, email, address, social[{label,href,handle}]}`. Staff edit all of this in the admin panel ("صفحه‌های ثابت" and "اطلاعات تماس"), so the text of these pages no longer lives in the frontend. On `faq`, each section is one question (`heading`) with its answer (`paragraphs`). Unknown slug: `404`.

- Payment gateway `kish` (IranKish) is implemented. `POST /api/orders/<number>/pay/` with `{"gateway": "kish"}` returns `method: "POST"` with `fields {tokenIdentity}`; submit it as a hidden form, same as `saderat`. Nothing else changes for the frontend.

- Payment gateway `saderat` (Bank Saderat) is implemented. `POST /api/orders/<number>/pay/` with `{"gateway": "saderat"}` returns `method: "POST"` with `fields {TerminalID, token}`; submit them as a hidden form. Nothing else changes for the frontend.

- New: `POST /api/orders/<number>/pay/` and the backend bank callback (`/api/payments/callback/<gateway>/`, redirects to `/payment/result?order=&status=&token=`). Differences from the draft: the token in the redirect is a **new** token that replaces the checkout one; `400` for an unknown gateway; unpaid orders auto-cancel after ~1 hour. Only the fake `dev` gateway (DEBUG only) exists until the bank documents arrive. See [FRONTEND_GUIDE.md](FRONTEND_GUIDE.md).

- New: `POST /api/checkout/`, `GET /api/orders/`, `GET /api/orders/<number>/`. Differences from the earlier draft: a `price_changed` problem also blocks checkout (send `price` per item to get this protection); stock is reserved at checkout; `429` limits are 20 orders/hour per IP and 10/hour per phone; `shipping_cost` is always `0` for now. Guest `access_token` is stored hashed and expires after 24 hours. Payment is still a draft. See [FRONTEND_GUIDE.md](FRONTEND_GUIDE.md) "Checkout and orders".

- New: `POST /api/cart/validate/`. Stateless cart check (real prices, stock, problems per line). Contract differs from the earlier draft in two ways: an unavailable product returns `null` for `name`, `slug`, `image`, `unit_price` and `line_total` (no details are leaked for inactive products), and a line may carry several problems at once. See [FRONTEND_GUIDE.md](FRONTEND_GUIDE.md) section 7.

## 2026-11-13

- Catalog API live: `GET /api/categories/`, `GET /api/brands/`, `GET /api/products/`, `GET /api/products/<slug>/`.
- Product `status` is stored as `1` active / `0` inactive. The API only returns active products, so nothing changes for clients.
- Pagination `next`/`previous` are **relative links** (`/api/products/?page=2`), not absolute URLs.
- `404` bodies are Persian: `{"detail": "یافت نشد."}`. All DRF messages (401, invalid page, required field) are Persian too. The one exception is CSRF failures (`CSRF Failed: ...`), documented in the guide.
- Product descriptions had literal `\n` text from the WooCommerce import; imported again with proper line breaks.
- OpenAPI schema added: `docs/openapi.yaml`, Swagger UI at `/api/docs/` (only when the backend runs with `DEBUG=True`).
- Draft contracts published for cart validation, checkout, payment and orders: [API_DRAFTS.md](API_DRAFTS.md).

## Earlier

- Auth API live: `GET /api/auth/csrf/`, `POST /api/auth/otp/request/`, `POST /api/auth/otp/verify/`, `GET|PATCH /api/auth/me/`, `POST /api/auth/logout/`.
