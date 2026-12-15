# Mobile: deal cover, item photos, minimum quantity and sets

Base `/api/v1`, Bearer token. Key and endpoint names are the ones from the app team's note. Errors come in the usual envelope; the code is in `errors[0].code` and `message` can be shown as is.

```json
{"success": false, "message": "Minimum 2 kg for Tomatoes.", "errors": [{"code": "deal_item_below_min"}]}
```

## Cover photo

| Endpoint | Behaviour |
|---|---|
| `POST /deals` | `images` takes at most 1 file, which becomes the thumbnail |
| `POST /deals/{deal_id}/images` | replaces the current cover. `is_thumbnail` is still accepted but ignored: the new image is always the thumbnail |
| `DELETE /deals/{deal_id}/images/{image_id}` | unchanged |

There is no `PUT /deals/{deal_id}/cover`; the `POST` above does the same. A deal that already has several images keeps them: a new cover replaces only the current thumbnail.

## Item photo

| Endpoint | Body | Returns |
|---|---|---|
| `POST /deals/{deal_id}/items/{item_id}/image` | multipart `file` (JPEG, PNG or WebP, max 5 MB) | 200, the deal |
| `DELETE /deals/{deal_id}/items/{item_id}/image` | none | 200, the deal; 404 if the item has no photo |

Owner only, draft only, like `PATCH /deals/{deal_id}/items/{item_id}`. The photo is in the item's `image_id` and `image_url`, never in the deal's `images`. `image_url` needs the Bearer token, like the cover. A product item without its own photo returns `image_url: null`: the API has never returned the product's image here.

## Minimum quantity

`min_quantity` (whole number, 1 or more, default 1) on create, `POST` and `PATCH` of deal items, and on every item returned in a deal. `POST /me/cart/items` adds to what is already in the cart, so the minimum is checked against the total.

## Sold as a set

| Where | Field |
|---|---|
| `POST /deals` (multipart), `PATCH /deals/{deal_id}` | `purchase_mode`: `individual` (default) or `all_together` |
| Every deal returned | `purchase_mode`, `set_price`, `set_original_price`. The prices are `null` for `individual`, and when an item has no such price |
| Deal groups in the cart | `purchase_mode`, `sets` (`null` for `individual`) |
| Order items | `sets` (`null` unless the deal is `all_together`) |

- `all_together` with one item is refused with `deal_bundle_needs_items`. Deleting an item so that one is left turns the deal into `individual`.
- Every item of a set needs a `deal_price` before the deal can be submitted.
- `purchase_mode` can change only while the deal is a draft.

| Endpoint | Body | Returns |
|---|---|---|
| `POST /me/cart/deals` | `{"deal_id": "<uuid>", "sets": 1}` | 201, the cart. Replaces the number of sets if the deal is already there |
| `PATCH /me/cart/deals/{deal_id}` | `{"sets": 2}` | 200, the cart; 404 if the deal is not in the cart |
| `DELETE /me/cart/deals/{deal_id}` | none | unchanged |
| `POST /deals/{deal_id}/orders` | `sets` instead of `items` for `all_together` | 201, the order |
| `POST /me/cart/checkout` | unchanged; the sets come from the cart | 201, the order |

The buyer must have joined the deal first, as for single items.

## Error codes

| Status | Code | When |
|---|---|---|
| 422 | `deal_cover_limit` | more than one file in `images` |
| 422 | `deal_item_min_above_quantity` | `min_quantity` above `quantity`, also when `quantity` is lowered |
| 422 | `deal_item_below_min` | cart or order quantity below the minimum |
| 422 | `deal_all_together` | items of a set sent one by one, or an order for a set without `sets` |
| 422 | `deal_bundle_needs_items` | a set with fewer than 2 items |
| 409 | `deal_purchase_mode_locked` | changing `purchase_mode` after the deal was submitted |
| 409 | `deal_out_of_stock` | not enough stock of an item for the sets asked for |

For `individual` deals the stock error is unchanged: 422 without a code. Using sets on an `individual` deal is a 422 without a code.

## Example: deal

```json
{
  "id": "1af46410-8e00-4a0b-8300-44a3e830c10a",
  "status": "published",
  "name": "Veg box",
  "description": null,
  "category": {"id": "eaefa027-a63a-49f4-9eef-707742a506a0", "name": "Veg"},
  "business": null,
  "participating_business": null,
  "stock_received_at": null,
  "creator": {"id": "39d97f35-97ef-49ae-b43d-0f3d72406689", "name": "Test User1", "profile_image_url": null},
  "reviewer": null,
  "promoter": null,
  "natives": [{"village_id": "466264a7-3a2a-4553-b0d7-d5a5f6a7a8a4", "village_name": "Kazhakkoottam", "is_primary": true}],
  "purchase_mode": "all_together",
  "set_price": "110.00",
  "set_original_price": "135.00",
  "items": [
    {
      "id": "e19e046d-b8a1-4b80-996f-d2677630148b",
      "product_id": null,
      "name": "Tomatoes",
      "description": null,
      "unit": "kg",
      "quantity": 10,
      "min_quantity": 2,
      "remaining_quantity": 10,
      "original_price": "50.00",
      "deal_price": "40.00",
      "discount_percent": 20,
      "image_id": null,
      "image_url": null,
      "sort_order": 0
    },
    {
      "id": "d50c09e5-7e0a-4cf2-864e-eb5d0f4a141b",
      "product_id": null,
      "name": "Onions",
      "description": null,
      "unit": "kg",
      "quantity": 5,
      "min_quantity": 1,
      "remaining_quantity": 5,
      "original_price": "35.00",
      "deal_price": "30.00",
      "discount_percent": 14,
      "image_id": null,
      "image_url": null,
      "sort_order": 1
    }
  ],
  "images": [],
  "thumbnail_url": null,
  "min_joiners": null,
  "joined_count": 1,
  "seller_type": "individual",
  "pickup_location": "Gate",
  "pickup_latitude": null,
  "pickup_longitude": null,
  "delivery_details": null,
  "delivery_options": ["instant", "route", "self_pickup"],
  "starts_at": "15-12-2026 01:18 PM",
  "valid_until": "16-12-2026 02:18 PM",
  "submitted_at": null,
  "acceptance_deadline": null,
  "published_at": null,
  "is_mine": false,
  "has_joined": true,
  "hold": null,
  "created_at": "15-12-2026 02:18 PM",
  "updated_at": "15-12-2026 02:18 PM"
}
```

## Example: cart with 2 sets of that deal

```json
{
  "deals": [
    {
      "deal_id": "1af46410-8e00-4a0b-8300-44a3e830c10a",
      "deal_name": "Veg box",
      "deal_status": "published",
      "thumbnail_url": null,
      "business_id": null,
      "business_name": null,
      "seller_name": "Test User1",
      "valid_until": "16-12-2026 02:18 PM",
      "purchase_mode": "all_together",
      "sets": 2,
      "items": [
        {
          "id": "ca616ef5-aa94-45f1-a284-a19b3421a1c8",
          "deal_item_id": "e19e046d-b8a1-4b80-996f-d2677630148b",
          "product_id": null,
          "name": "Tomatoes",
          "unit": "kg",
          "quantity": 4,
          "unit_price": "40.00",
          "line_total": "160.00"
        },
        {
          "id": "748c2037-8d65-4dee-8796-3d20a28248ca",
          "deal_item_id": "d50c09e5-7e0a-4cf2-864e-eb5d0f4a141b",
          "product_id": null,
          "name": "Onions",
          "unit": "kg",
          "quantity": 2,
          "unit_price": "30.00",
          "line_total": "60.00"
        }
      ],
      "subtotal": "220.00"
    }
  ],
  "businesses": [],
  "total_quantity": 6
}
```
