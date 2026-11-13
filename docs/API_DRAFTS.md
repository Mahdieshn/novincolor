# Draft API contracts (nothing pending)

**Status: DRAFT v0.** The endpoints below do not exist yet. The shapes below are the agreed starting point so the frontend can be built against mocks in parallel with the backend. Every change to a draft is recorded in [API_CHANGELOG.md](API_CHANGELOG.md) before it ships; when an endpoint goes live it moves into [FRONTEND_GUIDE.md](FRONTEND_GUIDE.md) and `openapi.yaml`.

Conventions are the same as the live API (see the guide, section 4): relative URLs with a trailing slash, JSON, integer toman, ISO UTC dates, Persian messages, CSRF header on every POST (including anonymous).

Build order on the backend (done) (see [PLAN.md](../PLAN.md)): ~~cart validation~~, ~~orders/checkout~~, ~~customer order list~~ (all done), and **payment** is live too. This file now only keeps the open decisions below.

---

## 1. Cart validation

**Live since 2026-11-13.** `POST /api/cart/validate/` is documented, with types and examples, in [FRONTEND_GUIDE.md](FRONTEND_GUIDE.md) section 7 and in `openapi.yaml`. Checkout below reuses exactly the same rules.

---

## 2. Checkout

**Live since 2026-11-14.** `POST /api/checkout/` is documented in [FRONTEND_GUIDE.md](FRONTEND_GUIDE.md) ("Checkout and orders") and in `openapi.yaml`.

---

## 3. Payment

**Live since 2026-11-14** (with a fake `dev` bank; the real Saderat and Kish adapters are waiting for the banks' technical documents). Documented in [FRONTEND_GUIDE.md](FRONTEND_GUIDE.md) ("Checkout and orders") and in `openapi.yaml`.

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
