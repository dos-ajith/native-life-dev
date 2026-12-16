# Deals: API guide

How a deal works from creation to payout, with the current endpoints. The numbered task sections (IU-1, PR-8, BIZ-5 to BIZ-9) have the full error and notification lists.

Base `/api/v1`, Bearer token. Success: `{"success": true, "message": "...", "data": ...}`. Error: `{"success": false, "message": "...", "errors": [...]}`. `message` can be shown as is.

## 1. Create a deal

`POST /deals`, `multipart/form-data`. Returns 201 and the deal as `draft`.

| Field | Required | Notes |
|---|---|---|
| `name`, `category_id` | yes | categories: `GET /categories?parent_slug=deals` |
| `starts_at`, `valid_until` | yes | ISO 8601; the end is in the future and after the start |
| `items` | yes | JSON array as text, 1 to 50 items |
| `delivery_options` | yes | repeat the key: `instant`, `route`, `self_pickup`. `self_pickup` needs `pickup_location` |
| `pickup_location` or `delivery_details` | at least one | |
| `pickup_latitude`, `pickup_longitude` | before submit | send both or neither |
| `images` | before submit | repeat the key, up to 6; the first is the thumbnail |
| `item_images` | no | item photos; see below |
| `purchase_mode` | no | `individual` (default) or `all_together`: buyers must order every item, in the same quantity |
| `description`, `min_joiners`, `business_id` | no | `business_id` only for a business deal |

Each item: `name` (required), `description`, `unit`, `quantity`, `original_price`, `deal_price`, `image_index`. `image_index` is the position of the item's photo in `item_images`, starting at 0. Every file in `item_images` must be used by an item.

```json
[
  {"name": "Tomato", "description": "Freshly picked", "unit": "kg", "quantity": 100, "original_price": "50.00", "deal_price": "40.00", "image_index": 0},
  {"name": "Onion", "unit": "kg", "quantity": 50, "deal_price": "30.00"}
]
```

In a business deal, every item is a product: `product_id`, `quantity` and `deal_price` (required), `description` and `image_index` (optional). Name, unit and original price come from the product.

Images are JPEG, PNG or WebP, max 5 MB each.

## 2. Edit the draft

Creator only, and only while the deal is a `draft`. All return the deal except deleting it.

| Endpoint | Use |
|---|---|
| `PATCH /deals/{deal_id}`, `DELETE /deals/{deal_id}` | change or delete the deal |
| `POST /deals/{deal_id}/items`, `PATCH` and `DELETE /deals/{deal_id}/items/{item_id}` | add, change or remove an item (JSON, includes `description`) |
| `POST /deals/{deal_id}/items/{item_id}/image` | add or replace the item's photo, multipart `file` |
| `DELETE /deals/{deal_id}/items/{item_id}/image` | remove the item's photo; 404 if it has none |
| `POST /deals/{deal_id}/images`, `DELETE /deals/{deal_id}/images/{image_id}` | add or remove a deal image |
| `POST /deals/{deal_id}/images/{image_id}/thumbnail` | choose the thumbnail |

Show an item's photo from its `image_url` (`null` without one) with the Bearer token. Item photos are never in the deal's `images`.

## 3. Submit and publish

`POST /deals/{deal_id}/submit`, no body. `data` is `{"deal": ..., "invited_count": ...}`. Show `message` and choose the screen from `deal.status`.

| Creator | What happens |
|---|---|
| Individual seller | the nearest business and the nearest Promoter are asked at the same time. Both must accept, then the Promoter publishes |
| Promoter, deal without a business | the nearest business is asked; the deal is published when it accepts |
| Business owner | the nearest Promoter is asked, then publishes |
| Promoter, deal for a business | published at once |

If nobody is left to ask, the deal goes back to `draft`.

| Who | Endpoint | Use |
|---|---|---|
| Business | `GET /me/participation-requests` | requests waiting for an answer, each with `expires_at` |
| Business | `POST /me/participation-requests/{deal_id}/accept` or `/decline` | no body |
| Promoter | `POST /deals/{deal_id}/accept` or `/decline` | no body. Accepting moves the deal to `in_review` |
| Promoter | `PUT /deals/{deal_id}/route-delivery` | `{"enabled": true}`, while `in_review` |
| Promoter | `POST /deals/{deal_id}/publish` | no body; 409 until a business has accepted |

Main statuses: `draft` → `pending_acceptance` → `in_review` → `published`. Others: `blocked`, `pending_owner_approval`, `on_hold`, `closed`, `cancelled`, `expired`.

## 4. The participating business

Once a business accepts, `participating_business` is filled and `pickup_location`, `pickup_latitude` and `pickup_longitude` are the business's. The seller drops the stock there.

| Endpoint | Use |
|---|---|
| `GET /me/participating-deals` | deals the business hosts |
| `POST /me/participating-deals/{deal_id}/stock-received` | no body; sets `stock_received_at` |
| `GET /me/participating-deals/{deal_id}/orders` | orders to hand over |

## 5. Order

1. `POST /deals/{deal_id}/join`
2. `GET /deals/{deal_id}/delivery-options`
3. `POST /deals/{deal_id}/orders`, or `POST /me/cart/items` then `POST /me/cart/checkout`

```json
{
  "customer_name": "Asha",
  "delivery_option": "self_pickup",
  "payment_method": "cash_on_delivery",
  "items": [{"deal_item_id": "<uuid>", "quantity": 2}]
}
```

`payment_method` is `cash_on_delivery` (default) or `online`. Optional: `customer_phone`, `address_id`, `route_id`, `representative_id`, `notes`.

When the deal's `purchase_mode` is `all_together`, an order has every item of the deal in the same quantity. For 2 sets, send each item with `quantity` 2. Anything else gives 422 `This deal is sold together. Order every item in the same quantity`. The cart accepts items one at a time; the check runs at checkout. Each entry of `deals` in `GET /me/cart` has the deal's `purchase_mode`, so the app can keep the quantities equal, and each item has `remaining_quantity` (how many can still be ordered, `null` for no limit).

## 6. Hand over

| When | Who | Endpoint |
|---|---|---|
| New order | seller | `POST /me/deal-orders/{order_id}/status` with `{"status": "confirmed"}` |
| `pickup_awaiting: true` (Delivery Partner collects) | hosting business | `POST /me/participating-deals/{deal_id}/orders/{order_id}/pickup` |
| | or seller | `POST /me/deal-orders/{order_id}/pickup` |
| `collection_awaiting: true` (buyer collects) | hosting business | `POST /me/participating-deals/{deal_id}/orders/{order_id}/collect` |
| | or seller | `POST /me/deal-orders/{order_id}/collect` |

Pickup and collect take `{"code": "123456"}`. The buyer, or their representative, reads the code from `collection_otp` on the order. A self pickup order cannot be marked delivered by hand.

## 7. Money

Example: goods for 80.00, participation commission 10%, other fees 0.

| Case | Hosting business | Seller |
|---|---|---|
| Paid online | earns 8.00 | earns 72.00 |
| Cash, business enters the OTP | takes 80.00, earns 8.00, so 72.00 to pay | gets 72.00 in payouts |
| Cash, seller enters the OTP | earns 8.00 | takes 80.00, owes 8.00 |

| Who | Earnings | Dues | Pay dues |
|---|---|---|---|
| Business | `GET /me/businesses/{business_id}/earnings` | `GET /me/businesses/{business_id}/dues` | `POST /me/businesses/{business_id}/dues/pay` |
| Seller | `GET /me/earnings` | `GET /me/dues` | `POST /me/dues/pay` |

The hosting business's commission has `beneficiary_type` `participating_business`.

## Not in the API

Don't send or expect `min_quantity`, `sets`, `set_price` or `set_original_price`. A deal sold together uses `purchase_mode` and the normal `items` list.
