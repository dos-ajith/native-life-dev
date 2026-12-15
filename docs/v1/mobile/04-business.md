# Mobile prompt: Business / Service Provider

Give this file to the mobile developer or their coding assistant: "Update the app for the task section below. Use only the endpoints, fields and errors listed; ask the backend team if something is missing."

## BIZ-1: Required location

Base `/api/v1`, Bearer token. No new endpoints; request and response shapes are unchanged. A business needs a map location before it can be sent for verification.

### What changed

| Endpoint | Change |
|---|---|
| `POST /businesses/{business_id}/resubmit` | refused while the business has no location (`latitude` and `longitude` are `null`) |

`POST /businesses` already requires `latitude` and `longitude`; that is unchanged.

### Errors

| Status | Message | When |
|---|---|---|
| 422 | `Pin the business location on the map before submitting it for verification` | resubmitting a rejected business that has no location |

### What the backend needs from the app

| When | Call | Send |
|---|---|---|
| Create business | `POST /businesses` (multipart) | `latitude` and `longitude` from a map pin |
| Rejected business with `latitude: null`, before Resubmit | `PATCH /businesses/{business_id}` | `{"latitude": <number>, "longitude": <number>}`, both together; a point outside a supported village returns 422 `The business location must be inside a supported village` |
| After the location is saved | `POST /businesses/{business_id}/resubmit` | no body |

## BIZ-2: Existing businesses without a location

Base `/api/v1`, Bearer token. No new endpoints; request and response shapes are unchanged. Businesses created before BIZ-1 may have no location (`latitude` and `longitude` are `null`). Deals cannot be submitted for them until the owner pins one.

### What changed

| Endpoint | Change |
|---|---|
| `POST /deals/{deal_id}/submit` | refused while the deal's business has no location, for the owner and for a Promoter. Drafts can still be created and edited |
| `GET /me/notifications` | new notification `type: "business_location_required"`, `entity_type: "business"`, `entity_id` = the business id. Sent once to the owner of each active business without a location; also arrives as a push and over the socket like other notifications |

### Errors

| Status | Message | When |
|---|---|---|
| 422 | `The business has no map location yet. Its owner must pin it before deals can be submitted for it` | submitting a deal whose business has no location |

### What the backend needs from the app

| When | Call | Send |
|---|---|---|
| A business in `GET /me/businesses` has `latitude: null` | show a banner on it: pin the location to submit deals | nothing |
| Tapping the banner or the `business_location_required` notification | open the business edit screen for `entity_id` | nothing |
| Owner pins the location | `PATCH /businesses/{business_id}` | `{"latitude": <number>, "longitude": <number>}`, both together; a point outside a supported village returns 422 `The business location must be inside a supported village` |
| Promoter gets the 422 on submit | show the message; the Promoter cannot fix it, the business owner must | nothing |

## BIZ-3: Verification checks the location

No change for the app: admins can no longer approve a business without a map location (`POST /admin/businesses/{business_id}/approve` returns 422). The owner sees the usual rejection, pins the location and resubmits, as in BIZ-1.

## BIZ-4: Participation settings

No change for the app: this adds two admin-only settings, the participation request timeout and the participation commission percent. Nothing uses them yet; participation requests (BIZ-5) and the commission (BIZ-9) will.

## BIZ-5: Participation requests

Base `/api/v1`, Bearer token. An individual seller's deal can ask a nearby business to take part. One business is asked at a time and its owner has a limited time to answer (admin setting, default 30 minutes). A decline or no answer passes the request to the next business. **No requests are sent yet:** submitting a deal starts them from BIZ-7, so the list stays empty until then. Build the screen now.

### New endpoints (business owner)

| Endpoint | Result |
|---|---|
| `GET /me/participation-requests` | a plain list (no pages) of requests waiting for your answer |
| `POST /me/participation-requests/{deal_id}/accept` | no body; `data` is the deal |
| `POST /me/participation-requests/{deal_id}/decline` | no body; `data` is `null` |

Each list item: `id`, `business` (`id`, `name`: which of your businesses is asked), `offered_at`, `expires_at` (when your turn ends), `deal` (same shape as `GET /deals/{deal_id}`). Use `deal.id` in the accept and decline paths, not the item's `id`. While the request is open you can also open `GET /deals/{deal_id}`.

### Errors

| Status | Message | When |
|---|---|---|
| 404 | `Your business has not been asked to take part in this deal` | not asked, or already answered |
| 409 | `This request is no longer open` | your turn ended |
| 409 | `This deal is no longer awaiting acceptance` | the deal was cancelled or is no longer waiting |
| 409 | `The business must be active to take part in this deal` | accept only: the business was deactivated or is no longer verified |

### New notifications (`entity_type: "deal"`, `entity_id` = the deal id)

| `type` | Sent to | Open |
|---|---|---|
| `deal_participation_requested` | the owner of the asked business | the participation requests list |
| `deal_no_business_accepted` | the seller: nobody agreed and the deal is back in drafts | the draft deal |
| `deal_participation_escalated` | the village's Native Admin, or Super Admins | nothing to do in the app |

### What the backend needs from the app

| When | Call | Send |
|---|---|---|
| Opening the requests screen, or tapping `deal_participation_requested` | `GET /me/participation-requests` | nothing |
| Showing a request | count down to `expires_at` | nothing |
| Tapping Accept or Decline | `POST /me/participation-requests/{deal_id}/accept` or `/decline` | no body; reload the list after any answer, also after a 404 or 409 |

Accepting also moves the deal's pickup location to your business; see BIZ-6.

## BIZ-6: Participant hub

Base `/api/v1`, Bearer token. When a business accepts a participation request, its location becomes the deal's pickup point: the seller drops the stock there, buyers collect there and Delivery Partners pick up there. The business owner then marks the stock as received. **Requests are still not sent until BIZ-7**, so build the screens now.

### New endpoints (business owner)

| Endpoint | Result |
|---|---|
| `GET /me/participating-deals` | paged list (`page`, `page_size`, optional `status`) of the deals your businesses take part in; items have the same shape as `GET /deals/{deal_id}` |
| `POST /me/participating-deals/{deal_id}/stock-received` | no body; `data` is the deal with `stock_received_at` set |

### What changed

| Where | Change |
|---|---|
| Every deal response | new `participating_business` (`id`, `name`, or `null`) and `stock_received_at` (or `null`) |
| Every deal response, once a business takes part | `pickup_location`, `pickup_latitude` and `pickup_longitude` are the business's address and pin, not the seller's. `business` stays `null` and `seller_type` stays `individual` |
| Self pickup orders | `pickup_location`, `pickup_latitude` and `pickup_longitude` are the business's too |
| `POST /me/participation-requests/{deal_id}/accept` | the returned deal already shows the new pickup point |
| `GET /deals/{deal_id}` | the owner of the participating business can open the deal at any status |
| Deal returned to draft or unpublished | `participating_business` and `stock_received_at` become `null` and the seller's own pickup is back |

Stock received is a record only: publishing and orders do not wait for it.

### Errors (`stock-received`)

| Status | Message | When |
|---|---|---|
| 404 | `Your business is not taking part in this deal` | not the owner of the participating business |
| 409 | `The stock for this deal was already marked as received` | already recorded |
| 409 | `This deal is no longer open, so no stock is expected` | the deal was cancelled or expired |

### New notifications (`entity_type: "deal"`, `entity_id` = the deal id)

| `type` | Sent to | Open |
|---|---|---|
| `deal_participation_accepted` | the seller: a business takes part, drop the stock there | the deal, showing the pickup address and map pin |
| `deal_stock_received` | the seller: the business has the stock | the deal |

### What the backend needs from the app

| When | Call | Send |
|---|---|---|
| Business owner opens the deals they take part in | `GET /me/participating-deals` | `page`, `page_size`, optional `status` |
| Business owner taps Stock received (show it only while `stock_received_at` is `null`) | `POST /me/participating-deals/{deal_id}/stock-received` | no body |
| Seller opens a deal with `participating_business` | show the business name, the drop-off address and whether the stock was received | nothing |

## BIZ-7: Parallel submission

Base `/api/v1`, Bearer token. No new endpoints; request and response shapes are unchanged. Submitting a deal that has no business (`business: null`) now asks the nearest business and the nearest Promoter at the same time. The participation requests from BIZ-5 and the drop-off from BIZ-6 are live from this task.

### What changed

| Endpoint | Change |
|---|---|
| `POST /deals/{deal_id}/submit` | a deal without a business also sends a participation request. If no business or no Promoter is nearby, the deal comes back as `draft` and `message` says which |
| `POST /deals/{deal_id}/submit` by a verified Promoter, deal without a business | no longer published at once: it stays `pending_acceptance` with `invited_count: 0` and is published as soon as a business accepts |
| `POST /deals/{deal_id}/publish` | refused until a business has agreed to take part |
| `POST /me/participation-requests/{deal_id}/accept` | a Promoter's own deal comes back as `published` |
| Either side has nobody left to ask | the deal returns to `draft`, the other request is cancelled, and a Promoter or business that had already accepted is no longer part of it |

Deals for a business work as before. A deal is waiting for a business when `business` and `participating_business` are both `null` and `status` is `pending_acceptance` or `in_review`.

### New messages

| Status | Message | When |
|---|---|---|
| 200 | `No business nearby could take part in this deal, so it is back in your drafts` | submit: `deal.status` is `draft` |
| 200 | `Deal submitted. It is published as soon as a nearby business agrees to take part` | submit: a Promoter's own deal |
| 409 | `A business must agree to take part before this deal can be published` | publish, before a business accepted |
| 422 | `This deal has already ended` | accepting a participation request after the deal's end date |

### New notifications (`entity_type: "deal"`, `entity_id` = the deal id)

| `type` | Sent to | Open |
|---|---|---|
| `deal_ready_to_publish` | the Promoter reviewing the deal: a business accepted | the deal in `GET /me/accepted-deals`, with Publish |
| `deal_acceptance_cancelled` | a Promoter or business owner who had accepted: the deal went back to draft | nothing; they can no longer open the deal |

### What the backend needs from the app

| When | Call | Send |
|---|---|---|
| After submit | show `message`, and use `deal.status` to choose the screen (`draft`, `pending_acceptance` or `published`) | nothing |
| Promoter reviews a deal that is waiting for a business | disable Publish and show "Waiting for a business" | nothing |
| Promoter gets `deal_ready_to_publish` | `POST /deals/{deal_id}/publish` when they tap Publish | no body |

## BIZ-8: Handover at the business

Base `/api/v1`, Bearer token. Every self pickup order is now handed over with a 6-digit **collection OTP**. The owner of a participating business can hand over the orders of the deals they host. A failed instant order is no longer cancelled: it goes back to the pickup point, and the buyer collects or cancels it there.

### New endpoints

| Who | Endpoint | Use |
|---|---|---|
| Participating business | `GET /me/participating-deals/{deal_id}/orders` | `page`, `page_size`, optional `status`. Paginated list |
| Participating business | `GET /me/participating-deals/{deal_id}/orders/{order_id}` | one order |
| Participating business | `POST /me/participating-deals/{deal_id}/orders/{order_id}/pickup` | `{"code": "123456"}`, the Delivery Partner's pickup code |
| Participating business | `POST /me/participating-deals/{deal_id}/orders/{order_id}/collect` | `{"code": "123456"}`, the collection OTP |
| Individual seller | `POST /me/deal-orders/{order_id}/collect` | same body |
| Business | `POST /me/businesses/{business_id}/orders/{order_id}/collect` | same body |
| Buyer | `POST /me/orders/{order_id}/collection-otp` | no body. New OTP, clears a lock |
| Representative | `POST /me/represented-orders/{order_id}/collection-otp` | no body. Same |

Each `collect` returns the order, now `delivered`.

An order from `/me/participating-deals/{deal_id}/orders` has `id`, `order_number`, `status`, `deal_id`, `customer_name`, `representative_name`, `delivery_option`, `payment_method`, `currency`, `total_amount`, `cancellation_reason`, `items`, `created_at`, the three `pickup_…` fields and the four fields below. It has no phone or address.

### New fields

| Field | Where | Meaning |
|---|---|---|
| `collection_awaiting` | every order response | true while the order can be collected: a `confirmed` or `shipped` self pickup order, or an instant order that came back |
| `collection_attempts_left`, `collection_locked` | every order response | 5 tries; locked at 0. `collection_attempts_left` is `null` while nothing waits to be collected |
| `returned_at` | every order response | when a failed instant order came back to the pickup point, otherwise `null` |
| `collection_otp` | `GET /me/orders/{order_id}` and `GET /me/represented-orders/{order_id}` only | the code to read out, otherwise `null`. With a representative, only they get it. Always `null` in lists |

`pickup_location`, `pickup_latitude` and `pickup_longitude` are now also filled on a deal's instant order once it came back.

### What changed

| Endpoint | Change |
|---|---|
| `POST /me/deal-orders/{order_id}/status`, `POST /me/businesses/{business_id}/orders/{order_id}/status` | `delivered` is refused for self pickup and returned orders: use `collect` |
| `POST /me/courier/requests/{request_id}/fail` (instant) | the order stays `shipped` instead of `cancelled`. `message` is `Delivery failed; bring the parcel back to the pickup point` |
| `POST /me/orders/{order_id}/cancel`, `POST /me/deal-orders/{order_id}/cancel`, `POST /me/businesses/{business_id}/orders/{order_id}/cancel` | also allowed while `status` is `shipped` and `returned_at` is set. The delivery fee is not refunded |

A failed route delivery still cancels the order after the last attempt.

### Errors

| Status | Message | When |
|---|---|---|
| 422 | `Enter the collection OTP of the buyer or their representative to hand this order over` | marking a self pickup or returned order `delivered` by hand |
| 422 | `The collection OTP is not correct` | wrong code; one try used |
| 422 | `Too many wrong collection OTPs; ask the buyer or their representative for a new one` | 5 wrong codes |
| 422 | `This order is not waiting to be collected` | collecting or renewing at any other time |
| 422 | `Your representative has the collection OTP for this order` | the buyer renews an order a representative collects |
| 404 | `Your business is not taking part in this deal` | not the owner of the participating business |

### New notifications (`entity_type: "order"`, `entity_id` = the order id)

| `type` | Sent to | Open |
|---|---|---|
| `order_returning` | buyer: delivery failed, the parcel is going back | the order |
| `order_back_at_pickup` | buyer: collect it or cancel it | the order, with the OTP, the pickup point and Cancel |
| `represented_order_back_at_pickup` | representative: collect it | the order in Orders I receive |
| `order_collected` | buyer: the order was collected | the order |
| `order_handed_over` | seller: the participating business handed an order over | the order |
| `returned_order_cancelled` | buyer, representative, seller and participating business, except whoever cancelled | the order |
| `returned_order_refund_due` | buyer who paid online: the amount to be refunded | the order |

`delivery_parcel_returned` now also goes to the participating business. A failed instant delivery no longer sends `delivery_failed` or `delivery_failed_refund_due`.

### What the backend needs from the app

| When | Call | Send |
|---|---|---|
| Buyer or representative opens an order with `collection_awaiting: true` | show `collection_otp` large, with the pickup point and a New OTP button | nothing |
| Seller, business or participating business opens an order with `collection_awaiting: true` | `POST …/collect` from a 6-digit field | `code` |
| Participating business opens an order with `pickup_awaiting: true` | `POST …/pickup` from a 6-digit field | `code` |
| Any of them opens a self pickup order | remove the "Mark delivered" button | nothing |
| Buyer or seller opens an order with `returned_at` set and `status: shipped` | show "Back at the pickup point" and Cancel; say the delivery fee is not refunded | optional `reason` |

## BIZ-9: Participation commission

A business that hosts an individual seller's deal now earns a commission on each of the deal's orders. The Super Admin sets the percent; it is fixed on the order at checkout and taken from the seller's earnings. No new endpoints, no new request fields, no new errors.

### New fields

| Field | Where | Meaning |
|---|---|---|
| `participation_commission_amount` | orders from `/me/participating-deals/{deal_id}/orders` | what the business earns on this order |
| `participation_commission_percent`, `participation_commission_amount` | every other order response with `commission_amount` | what the seller pays the hosting business; `0.00` without one |
| `participation_commission_amount` | every earnings entry and every total in an earnings summary | what was taken from the seller; `0.00` on the business's own line |

### What changed

| Endpoint | Change |
|---|---|
| `GET /me/businesses/{business_id}/earnings` and `/summary` | also return entries and a total with the new `beneficiary_type` value `participating_business`: the commission on deals the business hosts. `business` is still its own sales |
| `GET /me/businesses/{business_id}/dues` | `total_owed` also has the cash of hosted orders, and `earnings_offset` the business's unpaid participation commission. `amount_to_pay` is what is left |
| `POST /me/businesses/{business_id}/dues/pay` | the link is for `amount_to_pay`; paying it also settles the commission that was taken off |
| `POST /me/participating-deals/{deal_id}/orders/{order_id}/collect` | on a `cash_on_delivery` order the business takes `total_amount` in cash and owes all of it to the platform. Its owner gets `cod_dues_owed` |
| `GET /me/earnings` (individual seller) | when the hosting business took the cash, the entry has `payment_mode: "online"` and no dues: the platform pays the seller through payouts. When the seller entered the OTP, the seller owes the fees, now including the participation commission |

If the commission covers the dues, `dues/pay` is refused with the existing `422`; the next payout settles both.

### What the backend needs from the app

| When | Call | Send |
|---|---|---|
| Any screen that reads `beneficiary_type` | accept `participating_business`, label "Participation commission" | nothing |
| Hosting business opens a cash order with `collection_awaiting: true` | show "Take {total_amount} in cash" before the OTP field, and say it becomes the business's dues | nothing |
| Hosting business opens an order | show `participation_commission_amount` as what it earns | nothing |
| Seller opens an order or an earnings entry | show the participation commission next to the platform fee and commission when it is above 0 | nothing |

## BIZ-10: Ratings on the profile

A business profile now shows its average rating. Order ratings and booking ratings count together; ratings marked invalid are left out. No new endpoints, no new request fields, no new errors.

### New field

| Field | Where | Meaning |
|---|---|---|
| `rating.average` | `GET /explore/businesses/{business_id}` and `GET /businesses/{business_id}` | number from 1 to 5 with up to 2 decimals, for example `4.33`; `null` when nobody has rated the business |
| `rating.count` | the same two endpoints | how many ratings the average is made of; `0` without any |

`POST /businesses` also returns `rating`, always `{"average": null, "count": 0}`. The business lists (`GET /explore/businesses`, `GET /businesses`) do not have it, and the text of reviews is not returned.

The average also helps decide which business is asked first to host a deal. The app does nothing for that.

### What the backend needs from the app

| When | Call | Send |
|---|---|---|
| Anyone opens a business profile, or the owner opens their own business | show the stars, `rating.average` and `rating.count`; show "No ratings yet" when `count` is `0` | nothing |
| A buyer has just rated a business | load the profile again if it is open | nothing |
