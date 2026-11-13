# Draft API contracts (payment only)

**Status: DRAFT v0.** The endpoints below do not exist yet. The shapes below are the agreed starting point so the frontend can be built against mocks in parallel with the backend. Every change to a draft is recorded in [API_CHANGELOG.md](API_CHANGELOG.md) before it ships; when an endpoint goes live it moves into [FRONTEND_GUIDE.md](FRONTEND_GUIDE.md) and `openapi.yaml`.

Conventions are the same as the live API (see the guide, section 4): relative URLs with a trailing slash, JSON, integer toman, ISO UTC dates, Persian messages, CSRF header on every POST (including anonymous).

Build order on the backend (see [PLAN.md](../PLAN.md)): ~~cart validation~~, ~~orders/checkout~~, ~~customer order list~~ (all done), so only **payment** is still a draft.

---

## 1. Cart validation

**Live since 2026-11-13.** `POST /api/cart/validate/` is documented, with types and examples, in [FRONTEND_GUIDE.md](FRONTEND_GUIDE.md) section 7 and in `openapi.yaml`. Checkout below reuses exactly the same rules.

---

## 2. Checkout

**Live since 2026-11-14.** `POST /api/checkout/` is documented in [FRONTEND_GUIDE.md](FRONTEND_GUIDE.md) ("Checkout and orders") and in `openapi.yaml`.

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

**Live since 2026-11-14.** `GET /api/orders/` and `GET /api/orders/<number>/` (types `OrderSummary`, `OrderDetail`) are in [FRONTEND_GUIDE.md](FRONTEND_GUIDE.md). After payment is built the `payment` field of `OrderDetail` is filled from the gateway result.

---

## 5. Open decisions

These affect the contract; the answer will be recorded in the changelog.

| Decision | Current assumption |
| --- | --- |
| Shipping cost rules | `shipping_cost` is `0` until the rules exist; the field is already part of the contract (live) |
| Minimum order amount / maximum quantity per line | Quantity 1 to 99, no minimum |
| Gateway call format (GET redirect or POST form) | Handled generically by `method`/`url`/`fields` |
| Guest `access_token` lifetime | **Decided:** 24 hours |
| Saved addresses for signed-in users | Not in the first version; shoppers type the address at checkout |
| Canonical page URLs: trailing slash | No trailing slash; Nginx redirects the old WordPress form |
| `priceCurrency` in product JSON-LD | Undecided (toman has no ISO code) |
| Discount/coupon codes | Not in the first version |
