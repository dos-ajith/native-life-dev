# Mobile prompt: Delivery Partner

Give this file to the mobile developer or their coding assistant: "Update the app for the task section below. Use only the endpoints, fields and errors listed; ask the backend team if something is missing."

## DP-1: Delivery Partner role

Base `/api/v1`, Bearer token. No new endpoints. The `delivery-team` role is now `delivery-partner` ("Delivery Partner"), and any user can ask for it.

### What changed

| Endpoint | Change |
|---|---|
| All responses with a role (`GET /auth/me`, `GET /users/me/account-role`, profiles) | slug `delivery-team` is now `delivery-partner`; replace every check for the old slug |
| `GET /account-roles` | a fifth role: `delivery-partner`, `requires_verification: true` |
| `GET /upgrade-requests/roles` | also lists Delivery Partner |
| `/me/courier/*`, `/me/delivery-vehicles/*` | open only to an approved Delivery Partner; a pending applicant is refused |
| `GET /me/courier/profile` | `promoter`, `vehicle` and `courier_pay_per_delivery` are `null` for a partner who signed up themselves |

Changed error (HTTP 403): `Only an approved Delivery Partner can use this` (was `Only a delivery team member can use this`).

After approval the account holds only `delivery-partner` (Individual User is removed), with the same app features as an Individual User. Accounts that Promoters added to their team keep working and now report `account_role` as a verified Delivery Partner.

### What the backend needs from the app

| When | Call | Send |
|---|---|---|
| User picks Delivery Partner | `PUT /users/me/account-role` (multipart) | `role_id` from `GET /account-roles`; optional `document` |
| While pending | `GET /users/me/account-role` | show `verification_status`; keep the normal app, not the courier screens |
| Approved | `GET /auth/me` | show the courier screens when `roles` has `delivery-partner` |

Vehicle details, driving licence and their review come in later tasks.

## DP-2: Own vehicle and documents

Base `/api/v1`, Bearer token, approved Delivery Partner only. A partner can keep several vehicles; each has its own documents and verification status.

`bike`, `auto`, `van` and `truck` need `registration_number` and all three documents. `bicycle` needs neither. Each motor vehicle takes its own licence upload.

A `bicycle` is verified automatically when it is created (`verification_status` is `verified` at once); there is nothing to submit or approve, and `POST …/submit` returns `409`. A motor vehicle must be submitted and approved by a Native Admin before it can go online; until then `PUT /me/courier/availability` returns `422` "Only a verified vehicle can be used to go online".

### Endpoints

| Endpoint | Change |
|---|---|
| `POST` and `PATCH /me/delivery-vehicles` | new optional `registration_number` (max 20 characters) |
| `PUT /me/delivery-vehicles/{vehicle_id}/documents/{document_type}` | **new.** Multipart `file`: JPEG, PNG, WebP or PDF, 10 MB or smaller. Uploading again replaces it. Returns the vehicle |
| `GET /me/delivery-vehicles/{vehicle_id}/documents/{document_type}` | **new.** Returns the file |
| `POST /me/delivery-vehicles/{vehicle_id}/submit` | **new.** No body. Sends the vehicle for verification. Returns the vehicle |

`document_type`: `driving_licence`, `registration_certificate`, `insurance`.

New fields on every vehicle from `/me/delivery-vehicles`:

| Field | Value |
|---|---|
| `registration_number` | string or `null` |
| `verification_status` | `unsubmitted`, `pending`, `verified`, `rejected` |
| `rejection_reason` | string or `null` |
| `documents` | list of `id`, `document_type`, `file_name`, `content_type`, `file_size_bytes`, `updated_at` |
| `missing_documents` | document types still to upload (empty for a bicycle) |

### Status rules

- A new vehicle, and every existing one, is `unsubmitted`.
- Changing `vehicle_type`, `registration_number` or a document turns `pending` or `verified` back to `unsubmitted`; ask the user to submit again.
- A `rejected` vehicle stays `rejected`, with its reason, until it is submitted again.
- Changing `name` or `is_active` does not affect the status.

### New errors

| HTTP | Message |
|---|---|
| 422 | `Add the registration number before sending this vehicle` |
| 422 | `Upload these documents before sending this vehicle: <document types>` |
| 422 | `Document must be a JPEG, PNG, WebP, or PDF file` / `Document must be 10MB or smaller` |
| 409 | `This vehicle is already waiting for verification` / `This vehicle is already verified` |
| 409 | `This document was just uploaded; reload the vehicle and try again` |
| 404 | `Vehicle not found` / `Vehicle document not found` |

Admin approval and rejection come in DP-3, so a submitted vehicle stays `pending` until then. Going online with a verified vehicle comes in DP-5.

## DP-3: Admin review

Base `/api/v1`, Bearer token. No new mobile endpoints and no new request fields. Admins now approve or reject Delivery Partner requests and vehicles.

### What changes for the app

| Where | Change |
|---|---|
| `GET /me/delivery-vehicles` and `GET /me/delivery-vehicles/{vehicle_id}` | a `pending` vehicle now becomes `verified`, or `rejected` with `rejection_reason` |
| `GET /me/notifications` | new `type` values `delivery_vehicle_verified` and `delivery_vehicle_rejected`, with `entity_type: delivery_vehicle` and `entity_id` = the vehicle id |

The rejected message includes the reason: `Your vehicle '<name>' was not verified. Reason: <reason>`.

### What the app should do

- Open the vehicle screen when either notification is tapped.
- For a `rejected` vehicle, show `rejection_reason`, let the partner fix the details or documents, then call `POST /me/delivery-vehicles/{vehicle_id}/submit` again.
- Ask the partner to set a primary native place before requesting the role. The Native Admin of that village reviews the request and vehicles; without one, only a Super Admin can.

A third new type, `delivery_vehicle_submitted`, goes to admins only. No new errors for the app.

## DP-4: Delivery settings

No change for the app: these are admin-only settings, and the app starts using their effects from DP-5.

## DP-5: Go online / offline

Base `/api/v1`, Bearer token, `delivery-partner` role. Offers (later tasks) will go only to partners who are online with a verified vehicle.

### New endpoints

| Endpoint | Body | `data` |
|---|---|---|
| `GET /me/courier/availability` | none | availability |
| `PUT /me/courier/availability` | `vehicle_id`, `latitude`, `longitude` | availability (goes online, or switches vehicle) |
| `PUT /me/courier/availability/location` | `latitude`, `longitude`, optional `accuracy_m`, `recorded_at` (with time zone) | `null` |
| `DELETE /me/courier/availability` | none | availability (goes offline) |

Availability: `is_online`, `auto_offline_minutes`, `vehicle` (`id`, `vehicle_type`, `name`, `is_active`, `created_at`, `updated_at`), `latitude`, `longitude`, `location_updated_at`, `online_since`. When offline, every field after `auto_offline_minutes` is `null`.

### Errors

| Code | `message` | When |
|---|---|---|
| 404 | `Vehicle not found` | going online with a vehicle that is not yours |
| 422 | `This vehicle is deactivated; choose an active vehicle` | going online |
| 422 | `Only a verified vehicle can be used to go online` | going online |
| 422 | `This location is older than the last one or too old to show` | `recorded_at` is more than 60 seconds old |
| 409 | `You are offline; go online again` | sending a location while offline |
| 409 | `Go offline before changing the vehicle you are online with` | on the online vehicle: changing `vehicle_type` or `registration_number`, setting `is_active: false`, `DELETE`, or a document upload. Changing `name` is allowed |

### What the app should do

- Read the availability at launch and when the app returns to the foreground.
- When going online, send the chosen `vehicle_id` and the current position.
- While online, send the location every few seconds, including in the background. With none for `auto_offline_minutes`, the partner is taken offline. Points sent less than 5 seconds apart are accepted but ignored.
- On `You are offline; go online again`, stop sending and show the partner as offline.
- Live location sent during a route run also keeps an online partner online.

### Notification

`GET /me/notifications` has a new `type`, `delivery_partner_auto_offline`, with `entity_type: partner_availability`. Open the go-online screen when it is tapped.

## DP-6: Eligibility and ranking

No change for the app: this is the internal choice of which online partners can be offered a job, used from DP-7.

## DP-7: Instant offers

Base `/api/v1`, Bearer token. Instant delivery now goes to a Delivery Partner, not a Promoter. It applies to deal orders and shop orders.

### Buyer: checkout

- `GET /deals/{deal_id}/delivery-options`: the instant option now has `fee: null`, and appears whenever the deal has a pickup point (it no longer needs a Promoter fee). Get the fee from the new endpoint below. Shop checkout uses the same quote with `business_id`.
- `GET /delivery/instant-quote?address_id=…` plus exactly one of `deal_id` or `business_id`. `data`: `distance_km`, `fee`.
- Place the order with `delivery_option: instant` and `address_id`. Do not send `route_id`.
- `GET /delivery/eligible-routes`, `…/nearby` and `…/near-misses` return an empty list for instant. Do not show route selection.

| Code | `message` | When |
|---|---|---|
| 422 | `This address is too far from the pickup point for instant delivery` | quote or order |
| 422 | `This delivery option is not available for this deal right now` | quote or order, when there is no pickup point |
| 422 | `Send either deal_id or business_id` (in `errors`) | quote with both or neither |

### Buyer: after ordering

- The search starts when the seller confirms the order. Until a partner accepts, the delivery status is `requested`.
- Order delivery has a new field, `delivery_partner_name`. `rider_location` is the partner's position while the status is `accepted`.
- Status `expired` means no partner accepted. Offer "Request delivery again": `POST /me/orders/{order_id}/delivery/re-request` with `{}`. The fee stays the same.
- If the partner cancels, the whole order is cancelled.

### Delivery Partner: new endpoints

| Endpoint | `data` |
|---|---|
| `GET /me/courier/offers` | list of offers waiting for your answer |
| `POST /me/courier/offers/{request_id}/accept` | courier request |
| `POST /me/courier/offers/{request_id}/reject` | `null` |
| `POST /me/courier/requests/{request_id}/cancel` | courier request (the order is cancelled too) |

Offer: `request_id`, `order_number`, `pickup_name`, `pickup_address`, `pickup` (`latitude`, `longitude`), `shipping_address`, `destination`, `distance_km`, `delivery_fee` (what the buyer pays for delivery), `payment_method`, `amount_to_collect`, `currency`, `offered_at`, `expires_at`.

Courier requests have new fields `pickup_name`, `pickup_address`, `pickup` (may be `null`). Start, complete and fail work as before.

| Code | `message` | When |
|---|---|---|
| 409 | `This request is no longer open` | accept or reject after the offer expired, was withdrawn or went to someone else |
| 409 | `Finish your current job before accepting another` | accept |
| 422 | `Only an instant delivery you have not started can be cancelled` | cancel |

### What the app should do

- Show one offer with a countdown to `expires_at`, and the Accept and Reject actions. Refresh the list on the `delivery_offered` notification and when the app returns to the foreground.
- Show Cancel only on an accepted instant delivery that has not started, and warn that it cancels the order.
- Keep sending the online location during the job: it is what the buyer sees.

### Notifications

All have `entity_type: delivery_request` and the delivery request id, like the other delivery notifications.

| `type` | Who | When |
|---|---|---|
| `delivery_offered` | partner | a new offer; open the offers list |
| `delivery_partner_cancelled`, `delivery_partner_cancelled_refund_due` | buyer | the partner cancelled, so the order is cancelled |
| `delivery_no_partner_escalated`, `delivery_cancellation_escalated` | Native Admin or Super Admin | nobody accepted, or the partner cancelled |

The texts for "delivery accepted" and "delivery expired" no longer mention a Promoter.

## DP-8: Buyer choices when nobody is left

Base `/api/v1`, Bearer token. Buyer only.

### When to show the choices

The order delivery (`GET /me/orders/{order_id}/delivery`) has status `rejected` or `expired`, and the order status is `pending` or `confirmed`, and `delivery_option` is not `self_pickup`. Instant delivery ends as `expired` when no partner is left; route delivery can also end as `rejected`.

| Choice | Endpoint | `data` |
|---|---|---|
| Ask again (instant only; for route, choose another route as before) | `POST /me/orders/{order_id}/delivery/re-request` with `{}` | delivery |
| Collect it yourself | `POST /me/orders/{order_id}/delivery/self-pickup`, no body | order |
| Cancel the order | `POST /me/orders/{order_id}/cancel` (existing) | order |

### Self pickup

- The order now has `delivery_option: self_pickup`, `delivery_fee: 0` and a `total_amount` lowered by the old fee. The shipping fields are `null`. For a deal order, `pickup_location`, `pickup_latitude` and `pickup_longitude` are filled.
- Show the amount to pay or collect from `total_amount`. From here it is an ordinary self pickup order.
- The seller is notified. If the order was paid online, the buyer is told the delivery fee will be refunded; the rest of the payment stands.

### Cancel

Cancel now also works on a `confirmed` order in this state. Before, only `pending` orders could be cancelled. If the order was paid online, the buyer is told the full amount will be refunded.

### Errors

| Code | `message` | When |
|---|---|---|
| 422 | `This choice is available only after nobody accepted the delivery` | self pickup |
| 422 | `Self pickup is not available for this order` | self pickup, when the deal or shop does not offer it |
| 404 | `Order not found` | self pickup on an order that is not yours |
| 422 | `An order with status '…' cannot be cancelled` | cancel while a delivery is still possible |

### Notifications

`entity_type: delivery_request` and the delivery request id, like the other delivery notifications.

| `type` | Who | When |
|---|---|---|
| `delivery_fee_refund_due` | buyer | switched to self pickup after paying online |
| `delivery_cancelled_refund_due` | buyer | cancelled after paying online |
| `delivery_self_pickup_chosen` | seller | the buyer switched to self pickup |

## DP-9: Pickup code

Base `/api/v1`, Bearer token. Applies to instant deliveries a Delivery Partner accepted (deal and shop orders). Route deliveries do not change.

### Flow

1. The partner accepts the offer and goes to the pickup point. The courier request shows `pickup_code` (6 digits).
2. The partner shows the code to the seller. The seller enters it in the app; the order becomes `shipped` and the buyer is notified.
3. Only then can the partner start the delivery (`POST /me/courier/requests/{request_id}/start`, as before).

### Delivery Partner

| Endpoint | Change |
|---|---|
| `GET /me/courier/requests`, `GET /me/courier/requests/{request_id}` | new `pickup_code` (string while the instant delivery is accepted and not yet collected, else `null`) and `picked_up_at` (time or `null`) |
| `POST /me/courier/requests/{request_id}/pickup-code/renew` | **new.** No body. Gives a new code and clears the wrong-attempt count. Returns the courier request |
| `POST /me/courier/requests/{request_id}/start` | for an instant delivery, refused until the seller confirmed the pickup |
| `POST /me/courier/requests/{request_id}/cancel` | refused once the order was picked up |

### Seller (individual seller and business)

| Endpoint | Body | `data` |
|---|---|---|
| `POST /me/deal-orders/{order_id}/pickup` | `{"code": "123456"}` | order |
| `POST /me/businesses/{business_id}/orders/{order_id}/pickup` | `{"code": "123456"}` | order |

Show the code form on a `confirmed` order whose `delivery_option` is `instant`. For these orders `POST …/status` with `shipped` is now refused; remove the "Mark shipped" action. Five wrong codes lock the code until the partner renews it.

### Buyer

`GET /me/orders/{order_id}/delivery` has a new `picked_up_at`. Show "collected by the Delivery Partner" when it is set and `started_at` is `null`.

### Errors

| HTTP | Message | When |
|---|---|---|
| 422 | `The pickup code is not correct` | seller enters a wrong code |
| 422 | `Too many wrong pickup codes; ask the Delivery Partner for a new code` | five wrong codes |
| 422 | `This order is not waiting for a Delivery Partner to collect it` | confirm or renew when no accepted, uncollected instant delivery exists |
| 422 | `Have the seller confirm your pickup code before starting the delivery` | partner starts too early |
| 422 | `Enter the Delivery Partner's pickup code to hand this order over` | seller tries to mark such an order shipped |
| 422 | `Only an instant delivery that has not been picked up can be cancelled` | partner cancel (text changed) |

### Notification

`GET /me/notifications` has a new `type`, `delivery_picked_up`, for the buyer, with `entity_type: delivery_request`: "Your order … was collected by the Delivery Partner".

### Update: partner event, lock state, order id

- **Partner notification.** When the seller confirms the pickup the partner gets `delivery_pickup_confirmed` (`entity_type: delivery_request`, the request id). It also arrives as the realtime `notification.created` event, so the partner screen needs no polling. Renewing the code sends no event: the partner's own call returns the updated request.
- **Lock state on the seller's order.** Orders from `GET /me/deal-orders`, `GET /me/deal-orders/{order_id}`, `GET /me/businesses/{business_id}/orders` and `…/{order_id}` have new fields: `pickup_awaiting` (true while a partner is waiting to be confirmed), `pickup_locked` (true after five wrong codes) and `pickup_attempts_left` (5 down to 0, `null` when not awaiting). Show the lock before the seller tries; the partner's renew clears it.
- **Order id on notifications.** Every item from `GET /me/notifications` (and the realtime `notification.created` event) has a new `order_id`: the order for order and delivery notifications, `null` for others. `entity_id` is unchanged (for delivery notifications it is the delivery request id). Open the buyer's order screen with `order_id`.
- `pickup_code` is only on the courier request (`GET /me/courier/requests` and `…/{request_id}`), never on the offers list.

## DP-10: Failed instant delivery

**Changed by [BIZ-8](04-business.md):** the order is no longer cancelled; it stays open until the buyer collects or cancels it.

Base `/api/v1`, Bearer token, Delivery Partner. Applies to instant deliveries a Delivery Partner accepted and the seller has confirmed as picked up (DP-9). Route stops do not change.

### Flow

1. The partner cannot hand the parcel over and calls `POST /me/courier/requests/{request_id}/fail` (multipart, as before) with `reason`, optional `note` and a **required** `photo`.
2. The first failed attempt is final: the request becomes `failed`, the order is cancelled (a refund notice is sent if it was paid online) and the buyer is told. There is no retry day.
3. The partner takes the parcel back to the pickup point and calls `POST /me/courier/requests/{request_id}/return` (no body). The seller is notified.
4. Until step 3 the partner gets no new offers and cannot go on another job.

### Endpoints

| Endpoint | Change |
|---|---|
| `POST /me/courier/requests/{request_id}/fail` | for an instant delivery: `photo` required, final at once. Returns the courier request with `status: failed` |
| `POST /me/courier/requests/{request_id}/return` | **new.** No body. Returns the courier request |
| `GET /me/courier/requests`, `GET /me/courier/requests/{request_id}` | new `return_pending` (true while the parcel still has to go back) and `returned_at` |
| `GET /me/orders/{order_id}/delivery` (buyer) | new `returned_at` |

### Errors

| HTTP | Message | When |
|---|---|---|
| 422 | `Add a photo of the failed delivery attempt` | fail without a photo |
| 422 | `Collect the order from the pickup point before reporting a failed delivery` | fail before the seller confirmed the pickup (use cancel instead) |
| 422 | `There is no parcel to return for this delivery` | return when nothing is waiting to go back, or it was already returned |
| 404 | `Delivery request not found` | return on a request that is not yours |

### What the app should do

- On a `failed` request with `return_pending: true`, show "Take the parcel back to <pickup_name>" with a "Parcel returned" button.
- Keep the photo field required on the failed-attempt form for instant deliveries.

### Notification

`GET /me/notifications` has a new `type`, `delivery_parcel_returned`, for the seller, with `entity_type: delivery_request` and the delivery request id: "The Delivery Partner brought order … back to the pickup point". The buyer gets the existing `delivery_failed` or `delivery_failed_refund_due`.

## DP-11: Route with start and end only

Base `/api/v1`, Bearer token, verified Promoter. A route is now just a name and two map points. Delivery Partners are no longer chosen for a route: they are offered each run (later tasks).

### Endpoints

| Endpoint | Change |
|---|---|
| `POST /me/delivery-routes` | `courier_id` and `vehicle_id` removed (ignored if sent). `coverage_radius_m` is now optional: 100 to 20000, default `5000` when omitted. `path` stays optional |
| `PATCH /me/delivery-routes/{route_id}` | `courier_id` and `vehicle_id` removed (ignored if sent) |
| `GET /me/delivery-routes`, `GET /me/delivery-routes/{route_id}`, `GET /me/courier/routes` | unchanged shape; `courier`, `courier_id` and `vehicle` stay in the response but are `null` for new routes. Do not show them |

Minimum create body:

```json
{
  "name": "Morning route",
  "start_point": { "latitude": 9.9312, "longitude": 76.2673 },
  "end_point": { "latitude": 9.9816, "longitude": 76.2999 }
}
```

### What the app should do

- Remove the courier and vehicle pickers from the route form and the "Save courier and vehicle" action from the route card.
- Make the radius field optional; leave it empty to use the default. Show the saved `coverage_radius_m` as before.
- Routes that already had a courier keep it until the run offers task is released; new routes have none.

### Errors

No new errors. Deactivating or deleting a running route is still refused (409); the text is now `This route is running; wait until the courier finishes it to change it`. Changing only the name, radius or labels is allowed while it runs.

### Notifications

The route-assigned and route-unassigned alerts are no longer sent, because a route has no courier to assign.

## DP-12: Automatic stops

Base `/api/v1`, Bearer token. A route order now joins its route's next run on its own. The Promoter no longer accepts or rejects delivery requests, and requests no longer open to other Promoters.

### Endpoints

| Endpoint | Change |
|---|---|
| `POST /me/delivery-requests/{request_id}/accept` | **removed** (404) |
| `POST /me/delivery-requests/{request_id}/reject` | **removed** (404) |
| `GET /me/delivery-requests` (Promoter) | read-only list. `status` now defaults to `accepted` (route orders on your routes); also `delivered`, `failed`, `cancelled`, `expired`. Drop the "New" tab and the Accept and Reject buttons |
| `GET /me/orders/{order_id}/delivery` (buyer), `GET /me/represented-orders/{order_id}/delivery` | `open_for_claim` removed. A route order's delivery is `accepted` from the moment it is placed, with `promoter_id`, `promoter_name`, `route_id` and `route_name` set. `delivery_partner_name` stays `null` until a Partner is assigned to the run (later task). For route deliveries `expires_at` no longer means anything; do not show a countdown |
| `POST /me/orders/{order_id}/delivery/re-request` (buyer) | unchanged. A new route request is accepted at once; it is allowed only after the last request expired or was declined |

### What the app should do

- Promoter: remove the incoming request accept and reject flow. Show the list as route orders waiting for a run, read-only.
- Buyer: for a route order, show "Joined the next run of <route_name>" instead of "Waiting for the Promoter".
- Hide the "Offered to other promoters" state; it no longer exists.

### Errors

Removed: `This delivery request is no longer open` and `Choose one of your routes to accept this instant delivery` (no longer returned by any endpoint).

### Notifications

Promoters no longer get `delivery_requested` for new route orders. Requests placed before this change that were still waiting expire on their old deadline; the buyer gets `delivery_expired` and can re-request.

## DP-13: Route run offers

Base `/api/v1`, Bearer token. A route's run for a day is now offered to Delivery Partners one at a time, a set number of minutes before the Promoter's route start time (a Super Admin setting). The partner who accepts is assigned to that run only. A route no longer has a courier or vehicle.

### Endpoints

| Endpoint | Change |
|---|---|
| `GET /me/courier/run-offers` | **new.** Partner. The run offered to you now, or `[]` |
| `POST /me/courier/run-offers/{run_id}/accept` | **new.** No body. Assigns the run to you with the vehicle you are online with. Returns the run |
| `POST /me/courier/run-offers/{run_id}/reject` | **new.** No body. The offer moves to the next partner. Returns `data: null` |
| `GET /me/courier/routes`, `GET /me/courier/routes/{route_id}` | only routes where you hold an open run (accepted or running). `active_run` is set for both, so check `active_run.status` |
| `POST /me/courier/routes/{route_id}/start` | needs the accepted run for today; the vehicle is the one you accepted with |
| `GET /me/courier/summary` | `routes` lists only your open runs; a route's `vehicle` is the run's vehicle |
| `GET /me/delivery-routes`, `GET /me/delivery-routes/{route_id}` (Promoter) | new `run` object. `state` stays `not_started` until the partner starts |
| `POST /me/delivery-routes/{route_id}/run/retry` | **new.** Promoter. No body. Offers today's run again after nobody accepted. Returns the route |
| All route responses (Promoter, courier) | `vehicle`, `courier_id` and `courier` are **removed** from the route object; read them from `run` |
| `GET /me/orders/{order_id}/delivery` (buyer) | for a route order, `delivery_partner_name` is the partner assigned to that day's run, `null` until one accepts |

Run offer, from `GET /me/courier/run-offers`:

```json
{
  "run_id": "uuid",
  "route_id": "uuid",
  "route_name": "Morning run",
  "village_name": "Kowdiar",
  "run_date": "2026-12-10",
  "start": { "latitude": 8.5, "longitude": 76.9 },
  "end": { "latitude": 8.55, "longitude": 76.9 },
  "stop_count": 3,
  "offered_at": "...",
  "expires_at": "..."
}
```

Run, from accept and from `run` and `active_run` on routes:

```json
{
  "id": "uuid",
  "route_id": "uuid",
  "run_date": "2026-12-10",
  "status": "assigned",
  "started_at": null,
  "finished_at": null,
  "vehicle": { "id": "uuid", "vehicle_type": "bike" },
  "partner": { "id": "uuid", "name": "Asha K", "phone": "+91..." }
}
```

`status` is `offering`, `unassigned` (nobody accepted), `assigned`, `running`, `finished` or `expired`. The partner sees only `assigned` and `running`. `vehicle` is the full vehicle object, shortened here. `started_at` is `null` until the run starts.

### What the app should do

- Partner: show the run offer with a countdown to `expires_at` and Accept and Reject. Refresh it on the `delivery_run_offered` notification and when the app returns to the foreground. The partner must be online, with location updates running, to be offered a run.
- After accepting, open the route and show Start route. Starting is allowed on `run_date` only.
- A partner holding a pending run offer gets no instant offer, and the other way round.
- Promoter: on each route show the run state and `run.partner` (name, phone). When `run.status` is `unassigned`, show "Offer the run again" calling the retry endpoint.
- Stop using the route's `vehicle`, `courier_id` and `courier`.

### Errors

| HTTP | Message |
|---|---|
| 409 | `This request is no longer open` (accept or reject after the offer moved on or expired) |
| 409 | `Finish your current job before accepting another` |
| 422 | `Go online with a verified vehicle before accepting a run` |
| 404 | `Route not found` (start a route you hold no run for) |
| 422 | `This run is not scheduled for today` (start) |
| 422 | `The vehicle for this run is switched off` (start) |
| 404 | `Run not found` (retry on a route that is not yours) |
| 409 | `Only a run that nobody accepted can be offered again` (retry) |

### Notifications

| `type` | To | Meaning |
|---|---|---|
| `delivery_run_offered` | partner | a run is offered; the route name is in `message`, `entity_id` is the route id. There is no `run_id`, so get it from `GET /me/courier/run-offers` |
| `delivery_run_accepted` | Promoter | a partner accepted today's run |
| `delivery_run_not_accepted` | Promoter | nobody accepted; offer it again |

## Vehicles start inactive until verified

| Endpoint | Change |
|---|---|
| `POST /me/delivery-vehicles` | a bike, auto, van or truck is created with `is_active: false` whatever `is_active` is sent. A bicycle is created with `is_active: true` |
| `PATCH /me/delivery-vehicles/{vehicle_id}` | `is_active: true` on a vehicle that is not `verified` returns `422` "A vehicle can be activated only after it is verified". Changing `vehicle_type`, `registration_number` or a document of a verified motor vehicle sends it back to `unsubmitted` and sets `is_active: false` |
| `PUT /me/courier/availability` | an unverified vehicle now gets "Only a verified vehicle can be used to go online" before the deactivated message |

### What the backend needs from the app

| When | Do |
|---|---|
| Vehicle is not `verified` | show it as "Waiting for verification"; hide or disable the activate toggle |
| Vehicle becomes `verified` | show the activate toggle; the partner turns it on, approval does not activate it |
| After editing a verified motor vehicle | refresh the vehicle; it is `unsubmitted` and inactive until submitted and approved again |

## DP-14: Run flow

Base `/api/v1`, Bearer token. A run starts with the vehicle the partner accepted it with; the route has no vehicle of its own. Before the partner can finish a run, the route's Promoter must record that they received the cash on delivery collected on it. If the Promoter is unavailable, a Native Admin or Super Admin can finish the run instead; the cash then stays owed.

### Endpoints

| Endpoint | Change |
|---|---|
| `POST /me/courier/routes/{route_id}/finish` | `422` while cash collected on this run has not been received by the Promoter. Now returns `200` with the route and `active_run: null`; it returned `404` after a successful finish before |
| `GET /me/courier/cash/in-hand` | unchanged; shows the cash the partner must hand over |
| `GET /me/delivery-cash/in-hand` (Promoter) | unchanged; it includes the cash held by partners who ran the Promoter's routes |
| `POST /me/delivery-cash/handovers` (Promoter) | unchanged body `{ "courier_id", "amount" }`; use it for a run partner to let them finish |
| Run object (`run`, `active_run`) | new `finish_override_reason`: `null`, or the admin's reason when an admin finished the run |

### Errors

| HTTP | Message |
|---|---|
| 422 | `This route is not running` (finish; checked first) |
| 422 | `Deliver or mark every stop as failed before finishing the route` (finish; checked before cash) |
| 422 | `Hand the cash collected on this run to the Promoter before finishing the route` (finish) |

All three are `422`; tell them apart by `message`.

### Notifications

| `type` | To | Meaning |
|---|---|---|
| `delivery_run_finished_by_admin` | partner, Promoter | an admin finished today's run; its cash is still to be handed over. `entity_id` is the route id |

### What the backend needs from the app

| When | Do |
|---|---|
| Partner taps Finish and gets the cash error | show the amount from `GET /me/courier/cash/in-hand` and ask them to hand it to the Promoter |
| Promoter opens a run whose partner holds cash | offer Receive, calling `POST /me/delivery-cash/handovers` with that partner and amount |
| After finish | leave the route screen; a finished run's route is no longer in the partner's routes |
| `finish_override_reason` is set | show "Finished by an admin" with the reason, and that the cash is still owed |

## DP-15: Distance in km

Base `/api/v1`, Bearer token. Distances are in km with two decimals, sent as a string (for example `"3.40"`). A route run's distance is the route length from start to end. An instant delivery's distance is pickup to drop, fixed at checkout from the same figure that set the fee.

### Endpoints

| Endpoint | Change |
|---|---|
| `GET /me/courier/run-offers` | new `distance_km` on each offer: the route length now (never `null`) |
| Run object (`run`, `active_run`) | new `distance_km`: the route length stored when the run started; `null` before it starts and for runs started before this change |
| `GET /me/courier/requests`, `GET /me/courier/requests/{request_id}` | new `distance_km`: pickup to drop for instant deliveries; `null` for route stops and for requests made before this change |
| `GET /me/courier/offers` | `distance_km` unchanged in shape; it is now the checkout figure, so it matches the fee |

### Errors

None new.

### What the backend needs from the app

| When | Do |
|---|---|
| Showing a run offer, a run or an instant job | show `distance_km` with "km"; hide it when it is `null` |
| Doing maths with it | parse the string as a decimal, not a float |

## DP-16: Pay per km

Base `/api/v1`, Bearer token. A Delivery Partner now earns per km, paid by the platform. A delivered instant job earns the delivery fee the buyer was charged (pickup-to-drop km × the rate at checkout). A failed instant job earns the same fee once `POST /me/courier/requests/{request_id}/return` succeeds. A finished route run earns its `distance_km` × the Super Admin rate at finish, including a run an admin finished. Each job adds one earning straight away with `status` `available`. Nothing is added while the rate is 0. The Promoter's fixed per-delivery pay no longer applies to new deliveries.

### Endpoints

| Endpoint | Change |
|---|---|
| `GET /me/earnings` | each item has new `delivery_request_id` and `route_run_id` (UUID or `null`); `source_type` can now be `delivery_request` (instant job) or `route_run` (route run); `beneficiary_type` is `courier` |
| `GET /me/earnings?source_type=delivery_request` or `route_run` | new filter values |
| `GET /me/earnings/summary` | partner pay is counted in the `courier` totals |

For partner pay, `reference_number` is the order number for an instant job and `RUN-<yyyymmdd>-<8 characters>` for a run. `gross_amount` and `net_amount` are both the pay amount. `order_id` and `delivery` are `null` on these items. `route_run_id` becomes `null` if the Promoter later deletes the route; the earning stays.

### Errors

None new.

### What the backend needs from the app

| When | Do |
|---|---|
| Listing the partner's earnings | label `delivery_request` as "Instant delivery" and `route_run` as "Route run", with `reference_number` and `net_amount` |
| After finish or return succeeds | refresh the earnings screen if it is open; nothing else to send |

## DP-17: Dues and limits

Base `/api/v1`, Bearer token. Cash a Delivery Partner collects on an instant cash-on-delivery order (the whole order total) is now owed to the platform as dues. Dues are netted against the partner's earnings at payout. When the dues are more than the earnings, the partner pays the balance online. While the unpaid cash is over the Super Admin's cash-in-hand limit, the partner gets no new instant offers. Cash counts as paid once the online payment succeeds, or once a payout that nets it is paid. Route cash still goes to the Promoter as before.

### Endpoints

| Endpoint | Change |
|---|---|
| `GET /me/courier/statement` | **new.** Returns `currency`, `earnings_available`, `dues_owed`, `net_amount` (earnings − dues, can be negative), `amount_to_pay` (what to pay online, 0 if none), `payout_due` (what the next payout pays, 0 if none), `cash_in_hand` (unpaid instant cash, the figure checked against the limit), `cash_in_hand_limit`, `instant_offers_blocked` (bool), `pending_payment` (payment link object or `null`) |
| `GET /me/dues` | now includes the partner's instant COD dues. New fields `earnings_offset` (available earnings taken off the dues) and `amount_to_pay` (`total_owed` − `earnings_offset`, never below 0) |
| `POST /me/dues/pay` | for a partner, the link is for `amount_to_pay`, not `total_owed`. When it is paid, both the dues and the earnings it used are settled. If a link is still pending, it returns that link |
| `GET /me/earnings` | an instant cash job's item now has `dues_amount` (the cash collected) and `dues_status` `owed`, then `paid` or `offset`; its `status` becomes `settled` once paid by link. A cash job is now listed even when the delivery fee is 0 (`net_amount` 0) |
| `GET /me/courier/cash/in-hand` | now route cash only (owed to the Promoter); instant cash is no longer listed here, use the statement |

Payment link object: `id`, `status`, `payment_url`, `total_amount`, `currency`, `expires_at`, `paid_at`, `created_at`.

Sellers: on an instant cash order delivered by a partner, the seller's `/me/earnings` item now has `payment_mode` `online` and no dues, and the platform pays it through payouts.

### Errors

| Endpoint | Status | Message |
|---|---|---|
| `POST /me/dues/pay` | 422 | `Your earnings cover your COD dues; they are netted at your next payout` |
| `POST /me/dues/pay` | 422 | `You have no COD dues to pay` (unchanged) |

### What the backend needs from the app

| When | Do |
|---|---|
| Partner opens Earnings / Wallet | call `GET /me/courier/statement`; show earnings, dues, net, and either "Pay `amount_to_pay`" or "Next payout `payout_due`" |
| `instant_offers_blocked` is true | show that new instant offers are paused until dues are paid, with the pay button |
| Partner taps Pay | `POST /me/dues/pay`, open `payment_url`; on return refresh the statement (it updates after the payment webhook) |
| `pending_payment` is not `null` | offer to reopen its `payment_url` instead of creating a new one |
| Showing amounts | parse the strings as decimals |

## DP-18: Remove the Delivery Team

Base `/api/v1`, Bearer token. Promoters no longer have a delivery team. A Delivery Partner signs up through the role upgrade, adds their own vehicle and is matched by the platform. Delete any team screens in the app.

### Endpoints

| Endpoint | Change |
|---|---|
| `POST /delivery-team`, `GET /delivery-team`, `PUT /delivery-team/{member_id}/pay`, `GET /delivery-team/promoters`, `GET /delivery-team/vehicles` | **removed** (404) |
| `GET /me/courier/profile` | `promoter` and `courier_pay_per_delivery` removed. `vehicle` is the vehicle on the partner's open run, or `null` |
| `GET /delivery/eligible-routes`, `/delivery/eligible-routes/nearby`, `/delivery/eligible-routes/near-misses` | `vehicle_type` and `vehicle_name` removed (they were always `null` since routes stopped having a vehicle) |

### Errors

None new.

### What the backend needs from the app

| When | Do |
|---|---|
| Promoter menus | remove "My delivery team", "Team vehicles" and courier pay screens |
| Partner profile | stop reading `promoter` and `courier_pay_per_delivery`. There is no per-delivery pay rate any more: pay is per km (DP-16), and each job's pay is the `net_amount` of its `GET /me/earnings` item. Keep `GET /me/earnings/summary` for earnings totals; the balance card (dues, net, pay or next payout) uses `GET /me/courier/statement` (DP-17) |
| Buyer route options | stop reading `vehicle_type` and `vehicle_name` |

## DP-19: Offer again when a partner comes online

Base `/api/v1`, Bearer token. No new endpoints or fields.

### What changes

- When no Delivery Partner is left in an instant search (nobody online, or everyone declined or let the offer time out), the delivery still ends as `expired`, but the buyer now gets `delivery_waiting_for_partner` instead of `delivery_expired` (entity `delivery_request`, metadata `order_number`).
- If a partner goes online the same day (`PUT /me/courier/availability`) and can take it (pickup within their service radius, free, under the cash limit, not the buyer or seller, not already offered that request), the backend searches again by itself. The order gets a new delivery request with status `requested`, and the offer reaches a partner as a normal `delivery_offered`.
- Searches that expired before today, and orders switched to self pickup or cancelled, are not searched again. The buyer's choices from DP-8 (request again, self pickup, cancel) still work while the status is `expired`.

### Errors

None new.

### What the backend needs from the app

| When | Do |
|---|---|
| Buyer gets `delivery_waiting_for_partner` | show "Waiting for a Delivery Partner. We'll offer it again today when one comes online", keep the DP-8 choices, and refresh `GET /me/orders/{order_id}/delivery` |
| Buyer order delivery is `expired` | use the same waiting text instead of "nobody accepted" |
| Buyer order delivery goes back to `requested` | show "Looking for a Delivery Partner" again; hide the DP-8 choices |
| Partner taps Go online | nothing new to send; refresh `GET /me/courier/offers` on `delivery_offered` as before |
