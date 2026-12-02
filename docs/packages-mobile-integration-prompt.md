# Packages (Travel & Resorts): complete workflow and mobile API guide

Paste this whole file into your AI coding assistant as the brief, or work through it by hand. It describes the
Native Life backend as it runs today: **Packages plugin 1.6.0, core API 1.12**.

The API is the source of truth. At `{base_url}/docs`, the Swagger groups **"1.5 Businesses · Packages"**,
**"1.7 Orders · My Bookings"**, **"1.7 Orders · Business Bookings"** and **"1.7 Orders · Payments"** list every
field. The Postman collection has a request for every endpoint below.

---

## Part A: The workflow at a glance

### A.1 Who does what

| Role | What they do |
|---|---|
| **Business owner** (verified Travel or Resorts business) | Turns on Packages, picks Travel or Resorts, builds and publishes packages, approves Promoter packages, confirms bookings, cancels if needed |
| **Promoter** (verified) | Builds packages for nearby businesses and submits them for the owner's approval; can't publish |
| **Customer** (any logged-in user) | Browses Services, books, pays after confirmation, cancels under the package's policy |
| **Refund admin** (web admin panel, not mobile) | Sends refunds in Razorpay and marks them done |

### A.2 Package lifecycle

```
            owner: Publish                       owner: Unpublish
  draft ─────────────────────────────▶ published ◀──────────────▶ unpublished
    │                                     ▲
    │ promoter: Submit                    │ owner: Approve
    ▼                                     │
  pending_approval ───────────────────────┘
    │ owner: Reject (note)
    ▼
  rejected ── promoter edits ── Submit again ──▶ pending_approval
```

A package needs all of these before it can be published or submitted:
- destinations;
- media (for travel, at least one per destination);
- a business;
- pricing **and a cancellation policy**;
- a primary listing location.

### A.3 Booking, payment and refund lifecycle

```
customer: Book ─▶ requested ──owner: Reject (note)──▶ rejected
                     │
                     ├─customer: Cancel──▶ cancelled (nothing was paid)
                     │
                 owner: Confirm ─▶ confirmed + payment link (pending)
                     │
                     ├─ customer pays ─▶ payment: paid
                     │
                     ├─ customer: Cancel ─▶ cancelled
                     │     unpaid: link cancelled, nothing to refund
                     │     paid:   refund opened BY THE PACKAGE POLICY (only before start_date)
                     │
                     ├─ owner: Cancel ─▶ cancelled
                     │     paid: FULL refund opened
                     │
                     └─ owner: Mark completed ─▶ completed

refund: pending ──admin sends money in Razorpay + marks done──▶ refunded
        not_due  (the policy charge was 100%, so nothing comes back)
```

### A.4 Cancellation policy (how refunds are worked out)

Each package has 1–5 **tiers**. A tier says: "if the customer cancels at least `min_days_before` days before the
start date, keep `charge_percent`% of the package amount." For example:

| Days before start date | Charge | Customer gets back |
|---|---|---|
| 7 or more | 10% | 90% + the tax on that 90% |
| 2–6 | 50% | 50% + the tax on that 50% |
| under 2 (no tier reached) | 100% | nothing |

- Days are counted as `start_date − today`. The tier with the **highest `min_days_before` that is still ≤ that
  number** applies. If no tier applies, the charge is 100%.
- **The charge applies to the package amount** (`unit_price × party_size`). The tax on the kept part is kept; the
  tax on the refunded part is refunded.
  - Example: paid ₹10,000 + 5% tax = ₹10,500, with a 10% charge. Kept: ₹1,000 + ₹50 tax. **Refund: ₹9,450.**
- **The customer can't cancel a paid booking on or after its start date** (the API returns 409).
- **If the business cancels a paid booking, the customer always gets 100% back.**
- The policy is **frozen onto each booking** when it's made (`booking.cancellation_policy`), so later edits to
  the package don't change existing bookings.
- **Refunds are sent by hand by the Native Life admin team** through Razorpay. The app shows the status; it never
  calculates money itself.

---

## Part B: Prompt for the assistant

You are implementing the **Packages** feature in the Native Life mobile app. Build three role-based flows:
**Customer**, **Business owner** and **Promoter**. Use only the endpoints and rules in this document. Do not invent
fields, endpoints or statuses. Never calculate refund amounts in the app; always show what the API returns. If
something is not covered here, ask instead of guessing.

### 1. API ground rules

- **Base URL:** `{base_url}` = `https://<host>/api/v1`. Packages endpoints are under `{base_url}/plugins/packages`;
  bookings are core endpoints under `{base_url}`.
- **Auth:** every endpoint here needs `Authorization: Bearer <access_token>`, Explore included. Reuse the app's
  existing login and refresh handling (`POST /auth/refresh` on 401).
- **Success envelope:** `{"success": true, "message": "...", "data": ...}`. Show `message` in toasts.
- **Error envelope:** `{"success": false, "message": "...", "errors": [...]}`. Status codes:
  - 400/422: validation or business rule;
  - 401: not logged in;
  - 403: wrong role;
  - 404: not found, or not yours;
  - 409: state conflict (e.g. already approved, booking no longer cancellable, paid booking past its start date).
- **Publish and submit blockers** come back as 422 with `errors` = a list of
  `{"field": "route_points|media|business|pricing|cancellation_policy|primary_location", "message": "..."}`. Map
  each field to its wizard step (§5) and offer "Fix this" navigation; `pricing` and `cancellation_policy` both map
  to step 4.
- **Pagination:** list endpoints take `page` (1-based) and `page_size` (1–100, default 20) and return
  `data = {items, total, page, page_size, pages}`.
- **Money, percentages and coordinates are strings** in responses (`"1499.00"`, `"8.5714"`). Parse them as
  decimals; never use float maths for money.
- **Dates:** `YYYY-MM-DD`; timestamps: ISO 8601.
- **Enums you will see:**
  - Package `category`: `travel` | `resort`
  - Package `status`: `draft` | `pending_approval` | `published` | `unpublished` | `rejected`
  - Package list `tab`: `active` (published) | `inactive` (draft, unpublished, rejected) | `pending`
    (pending_approval)
  - Booking `status`: `requested` | `confirmed` | `rejected` | `cancelled` | `completed`
  - Payment `status`: `pending` | `paid` | `expired` | `cancelled`
  - Refund `status`: `pending` | `refunded` | `not_due`
  - Refund `reason`: `customer_cancelled` | `business_cancelled` | `paid_after_cancel`

### 2. Customer flow

**Entry:** the Explore **Services** tile.

1. **Category chips:** `GET /plugins/packages/explore/categories` returns
   `[{id: "travel"|"resort", name, package_count}]`.
2. **Place chips or map pins:** `GET /plugins/packages/explore/locations?q=&page=&page_size=` returns
   `{id, name, slug, latitude, longitude, package_count}`.
3. **Package list:** `GET /plugins/packages/explore/packages?category=&location_id=&q=&page=&page_size=`.
   - Each item has `id, business_id, category, title, description, cover_url, primary_location,
     destination_names[], direct_value, package_price, tax_percent, saving, discount_percent`.
   - Price line: `package_price` (+ `tax_percent`% tax if > 0), with `direct_value` struck through, then
     "`discount_percent`% off". Card subtitle: `destination_names.join(" → ")`.
4. **Package detail:** `GET /plugins/packages/explore/packages/{package_id}`.
   - **Map:** `route_points[]` (ordered by `sequence`, each with `name, latitude, longitude, media[]`) and
     `origin` (resorts only). Travel: draw straight lines between the route points in order. Resort: draw from
     `origin` to its single point.
   - **Media:** a gallery per destination. `kind` is `image` or `video`; `url` loads directly. Also show
     `cover_url`, `youtube_url`, `extra_content`, `inclusions[] {business_name, provides}`, `business_name` and
     the prices.
   - **Cancellation policy:** `cancellation_tiers[] {min_days_before, charge_percent}`, highest days first. Show it
     before booking, for example "Cancel 7+ days before: 10% charge · 2–6 days: 50% · less than 2 days: no
     refund". The last line ("less than N days: no refund") comes from the smallest `min_days_before`.
5. **Book:** `POST /businesses/{business_id}/bookings`, using the package's `business_id`:
   ```json
   {"item_id": "<package id>", "start_date": "2026-12-20", "end_date": "2026-12-22",
    "party_size": 2, "customer_name": "…", "customer_phone": "…", "note": "optional"}
   ```
   - `end_date` is optional and must be on or after `start_date`; `start_date` can't be in the past.
   - `party_size` is 1–100; `note` is up to 500 characters. Prefill name and phone from the profile.
   - On success, show "Booking #`booking_number` requested. The business will confirm." No payment happens here.
6. **My bookings:** `GET /me/bookings?status=&page=&page_size=` (omit `status` for all). Detail:
   `GET /me/bookings/{booking_id}`.
   - Suggested tabs: Active (`requested`, `confirmed`) and History (`completed`, `cancelled`, `rejected`).
   - Labels: requested → "Waiting for the business", confirmed → "Confirmed", rejected → "Not accepted" (show
     `response_note`), cancelled → "Cancelled", completed → "Completed".
   - Every booking includes `cancellation_policy[]` (the frozen tiers), `payment` (or null) and `refund` (or
     null).
7. **Pay:** shown only after the business confirms, and only if `booking.payment` is not null.
   - `payment` = `{status, payment_url, unit_price, party_size, subtotal, tax_percent, tax_amount, total_amount,
     currency, expires_at, paid_at}`. Show `unit_price × party_size = subtotal`, then tax, then total.
   - If `status == "pending"`, show **Pay now**. Open `payment_url` (Razorpay) in a Custom Tab or
     SFSafariViewController. When the app regains focus, call `POST /me/bookings/{booking_id}/payment/sync` and
     re-render from the returned booking. Also offer a manual **Check payment** button that makes the same call.
   - The sync call is the source of truth. Don't depend on catching the gateway's web redirect.
   - `payment` can be null on a confirmed booking when payments are off in that environment or the total is 0.
     Show "Confirmed" with no pay button.
8. **Cancel (two steps):**
   1. **Quote:** `GET /me/bookings/{booking_id}/cancellation` returns
      `{booking_id, can_cancel, blocked_reason, paid, days_before_start, charge_percent, charge_amount,
      charge_tax_amount, refund_amount, currency, cancellation_policy[]}`.
      - If `can_cancel` is false, hide or disable Cancel and show `blocked_reason` (e.g. "A paid booking can only
        be cancelled before its start date; contact the business").
      - If `paid` is true, confirm with the numbers from the quote, for example: *"You'll get ₹`refund_amount`
        back (cancellation charge ₹`charge_amount` + tax ₹`charge_tax_amount`). Refunds are sent by our team
        within a few working days."*
      - If `refund_amount` is "0.00", say clearly that nothing will be refunded.
      - If `paid` is false, a simple "Cancel this booking?" is enough.
   2. **Cancel:** `POST /me/bookings/{booking_id}/cancel` with `{"reason": "optional"}`. Re-render from the
      response. It returns 409 when the booking can't be cancelled; show `message`.
   - This works while the booking is `requested` or `confirmed`, and a **paid** booking only before its start
     date.
   - Cancelling also cancels any unpaid payment link, so it stops working. If the link couldn't be closed, you get
     a 409 ("try again in a moment").
9. **Refund status:** after a paid cancellation, `booking.refund` holds:
   ```
   {id, reason, status, days_before_start, paid_amount, charge_percent, charge_amount,
    charge_tax_amount, refund_amount, currency, adjustment_reason, provider_refund_id,
    refunded_at, created_at}
   ```
   - `pending`: "Refund of ₹`refund_amount` is being processed."
   - `refunded`: "₹`refund_amount` refunded on `refunded_at`" (with `provider_refund_id` as the reference).
     Refunds usually reach the customer's account 5–7 working days after being sent.
   - `not_due`: "No refund (cancelled inside the no-refund period)."
   - If `adjustment_reason` is set, the admin changed the amount; show it as the note.

### 3. Business owner flow

The business must be **active (verified)** and in a Service category (Travel or Resorts); otherwise Packages isn't
offered.

1. **Turn on Packages:** `GET /me/businesses/{business_id}/capabilities` returns `enabled_plugins`,
   `available_plugins` and `categories`. If `packages` is in `available_plugins` but not in `enabled_plugins`, show
   **Enable Packages**, which calls `POST /me/businesses/{business_id}/plugins/packages`. `DELETE` on the same path
   turns it off.
2. **Category:** `GET /plugins/packages/businesses/{business_id}/package-category` returns
   `{category, source, locked, options[{id, label, description}]}`.
   - If `category` is null, the owner must pick one: `PUT .../package-category` with
     `{"category": "travel"|"resort"}`. Creating packages is refused until then.
   - If `locked` is true, show it read-only.
3. **Default price (optional):** `GET`/`PUT /plugins/packages/businesses/{business_id}/package-default-price` with
   `{"default_price": 1999}`.
4. **Packages:** `GET /plugins/packages/businesses/{business_id}/packages?tab=active|inactive|pending`. Create and
   edit with the wizard (§5) using `{P}` = `/plugins/packages/businesses/{business_id}`.
   - **Publish** a draft or unpublished package: `POST {P}/packages/{id}/publish`. Returns 422 with blockers if
     something is missing.
   - **Unpublish:** `POST {P}/packages/{id}/unpublish`.
5. **Approving Promoter packages:** these appear in the `tab=pending` list. Review with
   `GET {P}/packages/{id}/preview`.
   - **Approve and publish:** `POST {P}/packages/{id}/approve`.
   - **Reject:** `POST {P}/packages/{id}/reject` with `{"note": "…"}` (required, up to 500 characters).
   - A pending package is read-only for everyone.
6. **Booking requests:** `GET /me/businesses/{business_id}/bookings?status=&page=&page_size=`. Detail:
   `GET /me/businesses/{business_id}/bookings/{booking_id}`. Make `customer_name` and `customer_phone` tappable.
   - **While `requested`:**
     - **Confirm:** `POST .../confirm`. This creates the customer's payment link.
     - **Reject:** `POST .../reject` with `{"note": "…"}` (note required).
   - **While `confirmed`:**
     - **Mark completed:** `POST .../complete`.
     - **Cancel:** `POST .../cancel` with `{"reason": "optional"}`. **If the customer has paid, they get a full
       refund.** Warn first: "The customer will be refunded ₹`payment.total_amount` in full."
   - Show `booking.payment.status` so the owner knows whether the customer has paid, and `booking.refund` (status
     and amount) on cancelled bookings.
   - When a customer cancels a paid booking under the policy, the owner keeps the cancellation charge (minus the
     usual platform fee and commission) in their earnings once the refund is done.

### 4. Promoter flow

All `/plugins/packages/promoter/*` routes need the **verified Promoter** role; anyone else gets 403.

1. **List:** `GET /plugins/packages/promoter/packages?tab=active|inactive|pending`.
2. **Create:** `POST /plugins/packages/promoter/packages` with `{title, description, route_points, category}`.
   The category (`travel` or `resort`) is fixed after this. No business is set yet.
3. **Wizard (§5)** with `{P}` = `/plugins/packages/promoter`. It has an extra **business step**:
   - `GET /plugins/packages/promoter/businesses?category=travel|resort` returns
     `{has_native_place, businesses[{id, name, distance_km, description, category, default_price}]}`. If
     `has_native_place` is false, ask them to set their native place first.
   - Save with `PUT {P}/packages/{id}/business` and `{"business_id": "…"}`.
4. **Submit:** `POST {P}/packages/{id}/submit` moves it to `pending_approval` and notifies the owner. Returns 422
   with blockers if anything is missing. **Promoters can't publish.**
5. **After review:**
   - Approved: the package becomes `published`.
   - Rejected: it becomes `rejected`. Show `rejection_note` and `approval_history[] {action, note, created_at}`,
     then let them edit and submit again.
   - Promoters can edit only `draft` and `rejected` packages. `POST {P}/packages/{id}/unpublish` exists for
     published ones.

### 5. Package wizard (owner and Promoter)

`{P}` = `/plugins/packages/businesses/{business_id}` for owners, `/plugins/packages/promoter` for Promoters.
- Every step saves on the server.
- Resume with `GET {P}/packages/{id}`, which returns `completed_steps[]` and `next_step` (1–5, or 6 = preview).
- Every write returns the full updated package (`PackageRead`); re-render from it.

1. **Information.**
   - Create with `POST {P}/packages`; edit with `PUT {P}/packages/{id}/information`.
   - Body: `{title (1–100), description (1–100), route_points: [{id?, name (1–120), latitude, longitude}]}`.
   - **Travel:** 2–20 pins in visiting order. **Resort:** exactly 1 pin. The server sets the resort's `origin`.
   - **When editing, send each existing point's `id`.** A point without an `id` is created as new. An existing
     point left out is deleted **with its media**, so warn before removing a pin that has media.
2. **Media.**
   - Upload with `POST {P}/packages/{id}/media` as multipart: one or more `files` plus `route_point_id`.
   - Allowed: JPG, PNG or MP4, up to 50 MB each, at most 10 per destination. Travel needs at least one file per
     destination.
   - Reorder with `PUT {P}/packages/{id}/media/order` and `{"media_ids": [...]}`. Delete with
     `DELETE {P}/packages/{id}/media/{media_id}`.
   - Extras: `PUT {P}/packages/{id}/extras` with `{youtube_url, extra_content}`.
3. **Business.**
   - Owner: already done. Promoter: see §4.3.
   - Optional inclusions: `PUT {P}/packages/{id}/inclusions` with `{"inclusions": [{business_name, provides}]}`.
4. **Pricing and cancellation policy** (the step is complete only when both are set).
   - **Pricing:** `PUT {P}/packages/{id}/pricing`.
     - Manual: `{"source": "manual", "direct_value": 2500, "package_price": 1999, "tax_percent": 5}`.
     - Default: `{"source": "business_default", "package_price": 1999, "tax_percent": 5}`. Here `direct_value`
       comes from the business's default price.
     - `package_price` must be ≤ `direct_value`. `tax_percent` is 0–100 and is added on top at payment.
   - **Cancellation policy:** `PUT {P}/packages/{id}/cancellation-policy`:
     ```json
     {"tiers": [{"min_days_before": 7, "charge_percent": 10},
                {"min_days_before": 2, "charge_percent": 50}]}
     ```
     - 1–5 tiers. `min_days_before` is 1–365 and must be unique; `charge_percent` is 0–100.
     - Each save replaces the whole policy, and the package returns it as `cancellation_tiers[]` (highest days
       first).
     - Suggested UI: an editable list of rows ("If cancelled at least [N] days before start, keep [X]%"), plus a
       live preview sentence and a "less than {smallest N} days: no refund" line.
     - Offer presets: "Flexible" (1 day: 0%), "Moderate" (7: 0%, 2: 50%), "Strict" (14: 10%, 7: 50%).
5. **Visibility** (where the package is listed in Explore; not the same as its destinations).
   - Pick or create places: `GET {P}/package-locations?q=` and `POST {P}/package-locations` with
     `{name, latitude?, longitude?}`.
   - Save: `PUT {P}/packages/{id}/visibility` with `{"primary_location_id": "…", "location_ids": [...]}`.
6. **Preview and finish:** `GET {P}/packages/{id}/preview` returns the customer view, including the policy. Then:
   - Owner: **Publish**.
   - Promoter: **Submit for approval**.

### 6. Notifications and realtime

Listen for the socket event `notification.created` and refresh the badge and list; push carries the same
notifications. Each notification has `{id, type, message, entity_type, entity_id, is_read, created_at}`.

Deep links by `entity_type`:

| `entity_type` | `type` | Who gets it | Open |
|---|---|---|---|
| `booking` | `booking_requested`, `booking_paid`, `booking_refund_completed` | owner | owner booking detail |
| `booking` | `booking_confirmed`, `booking_rejected`, `booking_completed`, `booking_refund_pending`, `booking_refunded` | customer | My booking detail |
| `booking` | `booking_cancelled` | the other side | that side's booking detail |
| `packages_package` | `plugin_approval_requested` | owner | package review screen |
| `packages_package` | `plugin_approval_approved`, `plugin_approval_rejected` | Promoter | Promoter package screen |
| `booking_refund` | `booking_refund_requested` | refund admins only | not shown in mobile; ignore it |

When a booking screen is open and a `booking_*` notification for that booking arrives, re-fetch the booking.

### 7. Acceptance checklist

- [ ] **Customer:**
  - browses by category and place, and opens a detail page with map, media and **cancellation policy**;
  - books, sees the booking in My bookings, and pays after confirmation (with sync on return);
  - cancels through the **quote → confirm** step and sees the refund status move from pending to refunded.
- [ ] **Owner:**
  - turns on Packages, sets the category (respecting `locked`) and a default price;
  - creates a package **with a cancellation policy** and publishes it;
  - approves or rejects Promoter packages;
  - confirms, rejects, completes and cancels bookings, and sees the full-refund warning when cancelling a paid
    booking.
- [ ] **Promoter:** creates a package (with policy), picks a nearby business, submits, sees a rejection note,
  fixes it and resubmits.
- [ ] **Errors:** 422 blockers (including `cancellation_policy`) take the user to the right step; 403 hides the
  Promoter section; 409 shows the server `message` and refreshes the screen.
- [ ] **Money:** shown only from API string decimals, never calculated in the app.

### 8. Still open (ask the backend team before building)

1. **Availability:** capacity per date isn't modelled; any date and party size within the limits can be requested.
2. **Refund timing:** refunds are sent by hand, so there's no fixed time between `pending` and `refunded`.
   Razorpay then takes about 5–7 working days to reach the customer.

---

## Appendix: Admin refund endpoints (web admin panel, for reference)

Access comes from two permissions, `booking.refund.view` and `booking.refund.manage`. Super Admin has both, and
other roles can be given them in admin role settings.

| Method | Path | Notes |
|---|---|---|
| GET | `/admin/booking-refunds?status=pending\|refunded\|not_due&page=&page_size=` | Includes booking number, customer and contact, `provider_payment_id` (to find the payment in Razorpay), `calculated_amount` and `refund_amount` |
| GET | `/admin/booking-refunds/{refund_id}` | One refund |
| POST | `/admin/booking-refunds/{refund_id}/mark-refunded` | Body `{"provider_refund_id": "rfnd_…", "refund_amount": null, "adjustment_reason": null}`. `refund_amount` defaults to the calculated amount; a different amount needs `adjustment_reason`; it can't be more than was paid. Notifies the customer and the business. |
