# Draft API contracts (not built yet)

**Status: DRAFT v0.** These endpoints do not exist yet. The shapes below are the agreed starting point so the frontend can be built against mocks in parallel with the backend. Every change to a draft is recorded in [API_CHANGELOG.md](API_CHANGELOG.md) before it ships; when an endpoint goes live it moves into [FRONTEND_GUIDE.md](FRONTEND_GUIDE.md) and `openapi.yaml`.

Conventions are the same as the live API (see the guide, section 4): relative URLs with a trailing slash, JSON, integer toman, ISO UTC dates, Persian messages, CSRF header on every POST (including anonymous).

Build order on the backend (see [PLAN.md](../PLAN.md)): ~~cart validation~~ (done), then orders/checkout, then payment, then the customer order list.

---

## 1. Cart validation

**Live since 2026-11-13.** `POST /api/cart/validate/` is documented, with types and examples, in [FRONTEND_GUIDE.md](FRONTEND_GUIDE.md) section 7 and in `openapi.yaml`. Checkout below reuses exactly the same rules.

---

## 2. Checkout (create an order)

### `POST /api/checkout/` (CSRF, anonymous allowed)

Request:

```json
{
  "items": [ { "product": 396, "quantity": 2 } ],
  "customer": { "first_name": "علی", "last_name": "رضایی", "phone": "09123456789" },
  "shipping": {
    "province": "تهران",
    "city": "تهران",
    "address": "خیابان ... پلاک ...",
    "postal_code": "1234567890"
  },
  "note": ""
}
```

- Signed in: the order belongs to the session user and `customer.phone` is **ignored** (taken from the account); `first_name` and `last_name` are still sent and stored on the order as a snapshot.
- Guest: the backend creates or finds an **unverified** user for the phone and attaches the order to it. This grants the guest nothing: they still cannot see order history without OTP.
- Prices are always computed by the server; any price the client sends is ignored.

Response `201`:

```json
{
  "order": { "...": "OrderDetail, see section 4" },
  "access_token": "k3J9...long-random..."
}
```

`access_token` lets the browser that placed the order read **that one order** (status and items, not the address or phone) without signing in. Keep it in memory or `sessionStorage` until payment finishes. It is returned only once; it expires after 24 hours.

Errors:

- `400` field errors, e.g. `{"customer": {"phone": ["شماره موبایل معتبر نیست."]}}`, or `{"shipping": {"postal_code": ["..."]}}`.
- `400` stock/price problems: the cart rules from `cart/validate` are applied again and every failing line is listed as `{"items": [ { "product": 396, "code": "insufficient_stock", "message": "..." } ]}` (codes: `unavailable`, `out_of_stock`, `insufficient_stock`). Re-run cart validation and show the result.
- `429` too many orders from one IP/phone.

---

## 3. Payment

Two bank gateways (Bank Saderat, Kish). The browser is sent to the bank and the bank sends it back. The backend talks to the bank; the frontend never sees gateway secrets.

### `POST /api/orders/<number>/pay/` (CSRF)

Request:

```json
{ "gateway": "saderat", "access_token": "k3J9..." }
```

`access_token` is needed only for guests; a signed-in owner uses the session. `gateway` is one of the values the shop enables (initially `saderat`, `kish`).

Response `200`:

```json
{
  "method": "POST",
  "url": "https://bank.example/pay",
  "fields": { "Token": "abc123" }
}
```

Banks differ, so the frontend handles the generic form:

- `method: "GET"`: `window.location.href = url` (the server already put everything in the URL; `fields` is empty).
- `method: "POST"`: build a hidden `<form method="POST" action="url">` with one hidden input per entry in `fields`, and submit it.

Errors: `404` unknown order, `403` wrong or missing token, `409` the order is not payable (already paid or cancelled), `502` the gateway is unreachable.

### The return trip (not an API call for the frontend)

The bank returns the browser to a **backend** URL (`/api/payments/callback/<gateway>/`) which verifies the payment with the bank, updates the order, and then redirects the browser to the frontend:

```
/payment/result?order=NC-100245&status=success&token=k3J9...
/payment/result?order=NC-100245&status=failed&token=k3J9...
```

The `status` in the URL is **only a hint for the first paint**. The page must read the real state from `GET /api/orders/<number>/?token=...` and show that. A failed payment leaves the order in `pending_payment` so the shopper can try again with `pay/`.

---

## 4. Orders

### Types

```ts
export type OrderStatus =
  | 'pending_payment'  // created, not paid (or payment failed; can retry)
  | 'paid'             // paid, waiting for processing
  | 'processing'       // being prepared
  | 'shipped'
  | 'delivered'
  | 'cancelled'

export interface OrderItem {
  product: number | null     // null if the product was later deleted
  name: string               // snapshot at purchase time
  slug: string | null
  image: ImageRef | null
  unit_price: number
  quantity: number
  line_total: number
}

export interface OrderSummary {
  number: string             // "NC-100245"
  status: OrderStatus
  status_label: string       // Persian text for display
  created_at: string
  total: number
  items_count: number
}

export interface OrderDetail extends OrderSummary {
  paid_at: string | null
  items: OrderItem[]
  subtotal: number
  shipping_cost: number
  total: number
  // Present only for the signed-in owner, omitted for token access:
  customer?: { first_name: string; last_name: string; phone: string }
  shipping?: { province: string; city: string; address: string; postal_code: string }
  note?: string
  payment?: { gateway: string; reference: string } | null
}
```

### `GET /api/orders/` (signed in)

Paginated `OrderSummary`, newest first. `401` when signed out.

### `GET /api/orders/<number>/`

- Signed in as the owner: full `OrderDetail`.
- Anyone with the order's `?token=<access_token>`: `OrderDetail` without `customer`, `shipping`, `note` and `payment`.
- Otherwise: `404` (not `403`, so order numbers cannot be probed).

---

## 5. Open decisions

These affect the contract; the answer will be recorded in the changelog.

| Decision | Current assumption |
| --- | --- |
| Shipping cost rules | `shipping_cost` is `0` until the rules exist; the field is already part of the contract |
| Minimum order amount / maximum quantity per line | Quantity 1 to 99, no minimum |
| Gateway call format (GET redirect or POST form) | Handled generically by `method`/`url`/`fields` |
| Guest `access_token` lifetime | 24 hours |
| Saved addresses for signed-in users | Not in the first version; shoppers type the address at checkout |
| Canonical page URLs: trailing slash | No trailing slash; Nginx redirects the old WordPress form |
| `priceCurrency` in product JSON-LD | Undecided (toman has no ISO code) |
| Discount/coupon codes | Not in the first version |
