# Mobile prompt: Individual User

Give this file to the mobile developer or their coding assistant: "Update the app for the task section below. Use only the endpoints, fields and errors listed; ask the backend team if something is missing."

## IU-7: Post Public / Private

Base `/api/v1`, Bearer token. No new endpoints; request and response shapes are unchanged.

### What changed

| Endpoint | Change |
|---|---|
| `POST /posts` | `visibility=private` no longer needs `community_id` |
| `PATCH /posts/{post_id}` | same as above |
| All post reads (`GET /posts`, `GET /posts/{slug}`, updates, search, saved, collections) | a private post without a community shows only to its author and users whose primary or secondary native place is the post's village; others get it filtered out (404 on detail) |

New error (HTTP 422, create and update): `Set your primary native place to create a private post`. It replaces the old "private requires community" rule.

### What the backend needs from the app

| When | Call | Send |
|---|---|---|
| Create / edit post | `POST /posts`, `PATCH /posts/{post_id}` (multipart) | `visibility` = `public` \| `private`; `latitude` + `longitude` so the post appears in the default feed |
| User has no primary village and picks Private | `GET /native-places/search?q=`, then `PUT /users/me/native-places/primary` | `{"village_id": "<uuid>"}` |

## IU-1: Pickup location pin

Base `/api/v1`, Bearer token. No new endpoints. The creator's pickup location is the first hub.

### What changed

| Endpoint | Change |
|---|---|
| `POST /deals` (multipart) | new optional `pickup_latitude`, `pickup_longitude` |
| `PATCH /deals/{deal_id}` (JSON, draft only) | same two fields; `null` for both clears the pin |
| All deal reads | deal now returns `pickup_latitude`, `pickup_longitude` (`null` when not pinned) |
| `POST /deals/{deal_id}/submit` | fails until the deal has a pin |

A business deal sent without coordinates takes the business location, if the business has one.

Errors (HTTP 422): `Pin the pickup location on the map before submitting the deal` (submit); `Provide both pickup_latitude and pickup_longitude` (create, update; shown in `errors[]` of a validation response).

### What the backend needs from the app

| When | Send |
|---|---|
| Individual deal | a map picker for the pickup location, starting at the user's current GPS; send both coordinates |
| Business deal | omit coordinates to use the business location; send them only if the creator moves the pin |
| Existing or AI-created draft without a pin | open the map picker, `PATCH` both coordinates, then submit |

## IU-2: Deal delivery options

Base `/api/v1`, Bearer token. No new endpoints. Every creator can offer `instant`, `route` and `self_pickup`. A representative is chosen by the buyer later (IU-6), not on the deal.

### What changed

| Endpoint | Change |
|---|---|
| `POST /deals/{deal_id}/accept` | new optional JSON body `delivery_options`; it replaces the creator's choices, omit to keep them |
| Order reads (buyer and seller) | new `pickup_location`, `pickup_latitude`, `pickup_longitude`; filled for `self_pickup` deal orders, otherwise `null` |

Errors (HTTP 422): empty or repeated options; `pickup_location is required when self pickup is offered`.

### What the backend needs from the app

| When | Do |
|---|---|
| Creating a deal | let the creator tick any of the three options |
| Promoter opens an invitation | show the deal's options as ticks; send the final list with accept |
| Showing checkout | use `GET /deals/{deal_id}/delivery-options`; instant and route appear only if the accepting Promoter has set a fee for them |
| Buyer views a self pickup order | show the pickup text and open map directions to the coordinates |

## IU-3: Rating model

No mobile change: internal data model and rules only; the rating endpoints arrive with IU-4.

## IU-4: Rate and review

Base `/api/v1`, Bearer token. Two new endpoints; only the order's buyer can call them (others get 404 `Order not found`).

### New endpoints

| Endpoint | Body | Returns |
|---|---|---|
| `GET /me/orders/{order_id}/ratings` | — | list of what can be rated: `subject_type` (`deal` \| `promoter` \| `delivery_partner` \| `business`), `target_id`, `target_name`, `low_only`, `rating` (`null` until rated) |
| `POST /me/orders/{order_id}/ratings` (201) | `{"subject_type": "...", "score": 1-5, "comment": "..."}` | the rating: `id`, `subject_type`, `score`, `comment`, `comment_hidden`, `invalid`, `created_at` |

The list is empty unless the order is `delivered`, or `cancelled` after a failed delivery attempt. After a failed delivery there is no deal entry, and every entry has `low_only: true`. Subjects missing from the order, and the buyer themself (for example a seller buying from their own business), are left out.

Errors: 422 `Give a reason for a low rating`; 422 `Only delivered orders or failed deliveries can be rated`; 422 `The deal cannot be rated after a failed delivery`; 422 `Only a low rating can be given after a failed delivery`; 422 `There is nothing of this type to rate on this order`; 422 `You cannot rate yourself`; 409 `You have already rated this for this order`. A score outside 1-5 is a validation error.

### What the backend needs from the app

| When | Do |
|---|---|
| Order detail, status `delivered` or `cancelled` | call `GET .../ratings`; show a row per entry with `target_name` |
| Entry has `rating` | show the stars and comment; no edit (one rating per subject per order) |
| Entry has no `rating` | star picker and text box; offer only 1-2 stars when `low_only`; require text for 1 or 2 stars; send `POST` |
| `comment_hidden` or `invalid` is true | show the rating to the buyer with a note; it is moderated |

## IU-5: Booking rating

Base `/api/v1`, Bearer token. Two new endpoints; only the booking's customer can call them (others get 404 `Booking not found`). A booking rating is a rating of the business and counts in its average with order ratings.

### New endpoints

| Endpoint | Body | Returns |
|---|---|---|
| `GET /me/bookings/{booking_id}/ratings` | — | same shape as the order list (IU-4): one entry with `subject_type: "business"`, `target_id`, `target_name`, `low_only: false`, `rating` (`null` until rated); empty until the booking is `completed`, and for the business's own owner |
| `POST /me/bookings/{booking_id}/ratings` (201) | `{"score": 1-5, "comment": "..."}` (no `subject_type`) | the rating, same shape as IU-4 |

Errors: 422 `Only completed bookings can be rated`; 422 `Give a reason for a low rating`; 422 `You cannot rate yourself`; 409 `You have already rated this booking`. A score outside 1-5 is a validation error.

### What the backend needs from the app

| When | Do |
|---|---|
| Booking detail, status `completed` | call `GET .../ratings`; reuse the order rating row from IU-4 |
| Entry has no `rating` | star picker and text box; require text for 1 or 2 stars; send `POST` with `score` and `comment` |
| Entry has `rating` | show it; one rating per booking, no edit |

## IU-6: Representative order

Base `/api/v1`, Bearer token. The buyer can name another registered user to receive the order. Delivery still goes to `address_id`, one of the buyer's own saved addresses, so the buyer saves the representative's address there first. The representative gets the handover OTP, live tracking and delivery notifications. The buyer no longer sees the OTP.

### Changed endpoints

| Endpoint | Change |
|---|---|
| `POST /deals/{deal_id}/orders`, `POST /me/cart/checkout`, `POST /businesses/{business_id}/orders`, `POST /me/cart/businesses/{business_id}/checkout`, `POST /me/cart/products/checkout` | optional body field `representative_id` (a user id from `GET /users?search=`) |
| `OrderRead` (all order responses) | new `representative_id`, `representative_name` (`null` when the buyer receives it) |
| `GET /me/orders/{order_id}/delivery` | `handover_otp` stays `null` when the order has a representative |
| `GET /me/courier/routes/{route_id}/stops`, `GET /me/courier/requests/{id}`, `GET /me/delivery-routes/{route_id}/stops` | new `representative_name`, `representative_phone` |
| `delivery.location.updated` socket event | also sent to the representative, with `order_id` |

### New endpoints (for the representative)

| Endpoint | Returns |
|---|---|
| `GET /me/represented-orders?page=&page_size=&status=` | page of orders you receive: `id`, `order_number`, `status`, `buyer_id`, `buyer_name`, `delivery_option`, `payment_method`, expected delivery fields, `shipping_address` and coordinates, `pickup_location` and coordinates (self pickup), `currency`, `total_amount`, `items`, `created_at` |
| `GET /me/represented-orders/{order_id}` | one of those orders |
| `GET /me/represented-orders/{order_id}/delivery` | same shape as the buyer's delivery view, with `handover_otp` and `rider_location` |

Anyone else gets 404 `Order not found`.

### New notifications

| `type` | To | `entity_type` / `entity_id` |
|---|---|---|
| `order_representative_named` | representative, when the order is placed (cash) or paid (online) | `order` / order id |
| `represented_delivery_started` | representative; the message contains the OTP | `order` / order id |
| `represented_delivery_attempt_failed` | representative, with the new date | `order` / order id |
| `represented_delivery_delivered` | representative | `order` / order id |
| `delivery_started_with_representative` | buyer, in place of `delivery_started`; no OTP | `delivery_request` / request id |

Errors at checkout: 422 `You cannot name yourself as the representative`; 404 `Representative not found` (unknown, inactive, or a block in either direction).

### What the backend needs from the app

| When | Do |
|---|---|
| Checkout | add "Someone else receives it": search with `GET /users?search=`, send the chosen `id` as `representative_id`; remind the buyer to pick or save the receiver's address |
| Buyer views an order with `representative_name` | show "Received by …"; on the delivery screen say the representative has the OTP |
| Profile / orders menu | add "Orders I receive" using `GET /me/represented-orders` |
| Notification with `entity_type: "order"` and a `represented_*` or `order_representative_named` type | open the "Orders I receive" detail for `entity_id` |
| Representative opens a delivery | show `handover_otp` and track `rider_location` and `delivery.location.updated` events |
| Self pickup | the representative is notified and sees the pickup point; the pickup OTP comes later (BIZ-8) |
| Courier stop / request has `representative_name` | show "Hand over to … · phone"; they have the OTP |

## Connects member count

| Endpoint | Change |
|---|---|
| `GET /me/connects` | `data.mem_count`: all active members except you, including people you already follow. `data.total` still counts only people you have not followed yet |

### What the backend needs from the app

| When | Do |
|---|---|
| Connects / community screen | show `mem_count` as the member count; keep using `total` and `pages` for paging the list |

## Role changed by an admin

| Endpoint | Change |
|---|---|
| `GET /me/notifications` | two new types: `role_upgraded` ("An admin gave you the {role} role") and `role_downgraded` ("An admin removed your {role} role. Reason: …"). `entity_type` is `user`, `entity_id` is your own user id |

### What the backend needs from the app

| When | Do |
|---|---|
| Notification `role_upgraded` or `role_downgraded` | refresh `GET /auth/me` so the role, tabs and menus match; no deep link needed |
| `role_downgraded` | show the reason from the notification text; a Delivery Partner is taken offline, so stop sending location updates |

## NL-76: Documents per role

Base `/api/v1`. Each role now says which verification documents it needs, and files are uploaded per document key. Admins change the lists, so build the Documents step from the API, never from a fixed list. Aadhaar is unchanged (its own endpoint).

### What changed

| Endpoint | Change |
|---|---|
| `GET /account-roles` (no token needed) | each role has `documents`: `[{key, label, hint, required, formats, max_size_mb, max_files}]`; `[]` when the role needs nothing extra. `label` and `hint` are in English; translate them in the app as for other text |
| `GET /upgrade-requests/roles` | each role has the same `documents` list |
| `PUT /users/me/account-role` | multipart: `role_id` plus one file field per key, named `documents[<key>]`, e.g. `documents[trade_licence]`; repeat the field for a key with `max_files` above 1 |
| `POST /users/me/account-role/verification`, `PUT /users/me/account-role/verification/document` | take the same `documents[<key>]` fields. After a rejection, send only the documents to replace; the others are kept. On a request still under review, each key sent replaces only that key's files. `document` on the PUT is now optional |
| `POST /upgrade-requests` | takes the same `documents[<key>]` fields |
| `GET /users/me/account-role/verification` | new `documents` list (every file of the request, each with `document_key`); `document` (latest file) stays |
| Admin `GET /admin/upgrade-requests…` | each document has `document_key` |

The single `document` field still works for older app builds, without the per-key checks. Do not send `document` and `documents[...]` together.

### Errors (HTTP 422)

Each has `errors: [{"field": "documents[<key>]", "code": "..."}]` so the app can mark the right slot.

| `code` | Message | When |
|---|---|---|
| `required` | `Attach the required documents: <labels>` | a `required` key is missing (kept documents from a rejected request count as sent) |
| `unknown_key` | `This role does not ask for a document with the key <key>` | key not in the role's list |
| `too_many_files` | `<label>: attach at most <n> file(s)` | more files than `max_files` |
| `invalid_format` | `<label>: the file must be one of <formats>` | file type not in `formats` |
| `too_large` | `<label>: each file must be at most <n> MB` | file over `max_size_mb` |
| — | `Send either document or documents[<key>] fields, not both` | both field styles sent |
| — | `Attach a document, or one file per document key as documents[<key>]` | `PUT …/verification/document` with no file |

### What the backend needs from the app

| When | Call | Send |
|---|---|---|
| Show the role picker and Documents step | `GET /account-roles` | nothing extra |
| Submit the chosen role | `PUT /users/me/account-role` | `role_id` and `documents[<key>]` files; check `formats`, `max_size_mb`, `max_files` and `required` before sending |
| Re-upload after rejection | `PUT /users/me/account-role/verification/document` | only the `documents[<key>]` files being replaced |

## Single-device sign-in

An app account can be signed in on only one device at a time. Admin (web panel) accounts are not affected.

### Endpoint changes

| Endpoint | Change |
|---|---|
| `POST /auth/login` | new body field `force_login` (boolean). Send `false` on the first attempt and `true` after the user confirms |
| `POST /auth/phone/verify-otp` | same `force_login` field. The same OTP works for the forced retry |
| `POST /auth/google/sign-in` | same `force_login` field. The same `id_token` works for the retry |

Registration, `POST /auth/refresh` and the link endpoints are unchanged.

When `force_login` is left out, the check is skipped and sign-in works as before. That only keeps older app builds working until the update ships: the new app must always send the field.

### New error (HTTP 409)

| `code` | Message | When |
|---|---|---|
| `active_on_another_device` | `Your account is signed in on another device. Continue to sign in here and sign out the other device.` | sign-in with `force_login: false` while another device is still signed in |

Body: `{"success": false, "message": "...", "errors": [{"code": "active_on_another_device"}]}`.

### What happens on `force_login: true`

- Every other session of the account is ended: its access and refresh tokens stop working (`401`).
- Every FCM device token of the account is deleted, so the old device gets no more pushes.
- The old device's open WebSocket is closed with code `4401` and reason `Signed in on another device`.

### What the backend needs from the app

| When | Call | Send |
|---|---|---|
| Sign-in returns 409 `active_on_another_device` | show the message with Continue and Cancel | nothing |
| User taps Continue | repeat the same sign-in call | the same body plus `"force_login": true` |
| After signing in | `POST /me/devices` | register this device's FCM token again (the force step deleted the old ones) |
| Old device gets `401` and refresh fails, or the WebSocket closes with reason `Signed in on another device` | clear local tokens and go to sign-in | tell the user they were signed out because the account was used on another device |
| User signs out | `DELETE /me/devices` with this device's token, then `POST /auth/logout` | so the next sign-in elsewhere is not asked to confirm |

## Single-device sign-in: signed out elsewhere on refresh

Base `/api/v1`. The old device now learns why it was signed out from `POST /auth/refresh`, so the "another device" message works even when the app was closed or had no WebSocket connection.

### Endpoint changes

| Endpoint | Change |
|---|---|
| `POST /auth/refresh` | a refresh token ended by a forced sign-in on another device returns 401 with `errors: [{"code": "signed_in_elsewhere"}]`. Expired, logged-out or already-used refresh tokens still return the old 401 with `errors: []` |

Other endpoints are unchanged: their 401 on an ended access token carries no code. Refresh the token as usual, and the refresh tells you why.

### New error (HTTP 401)

| `code` | Message | When |
|---|---|---|
| `signed_in_elsewhere` | `Your account was signed in on another device, so you were signed out here. Sign in again to continue.` | `POST /auth/refresh` with a refresh token ended by `force_login: true` on another device |

Body: `{"success": false, "message": "...", "errors": [{"code": "signed_in_elsewhere"}]}`.

Sessions ended before this change have no recorded reason; those devices still get the generic 401 once.

### What the backend needs from the app

| When | Call | Send |
|---|---|---|
| Any call returns `401` | `POST /auth/refresh` | the stored refresh token, as today |
| Refresh returns 401 with code `signed_in_elsewhere` | clear local tokens and go to sign-in | show the "signed out because the account was used on another device" message, as for the WebSocket close `4401` |
| Refresh returns 401 with no code | clear local tokens and go to sign-in | show "Session expired" |

## Deal item photos

Base `/api/v1`. A deal item can have its own photo. Everything else about creating, editing and submitting a deal works as before, so an app that sends none of these fields keeps working. Applies to every deal creator, including promoters and business owners.

### Endpoint changes

| Endpoint | Change |
|---|---|
| `POST /deals` (multipart) | new optional file field `item_images` (repeat the key for each photo), and a new optional `image_index` on each object in `items` |
| `POST /deals/{deal_id}/items/{item_id}/image` | new. Multipart `file`. Adds the item's photo or replaces the current one. Returns 200 and the deal |
| `DELETE /deals/{deal_id}/items/{item_id}/image` | new. Removes the item's photo. Returns 200 and the deal |

- `image_index` is the position of the photo in `item_images`, starting at 0. Leave it out for an item without a photo.
- Photos are JPEG, PNG or WebP, max 5 MB each. They don't count towards the 6 deal images and are never in the deal's `images`.
- The two new endpoints work only for the deal's creator, while the deal is a draft.
- To show the photo, use the item's `image_url` (`null` without a photo). It needs the Bearer token, like the deal images.
- `description` on an item is not new: it is accepted on `POST /deals`, `POST` and `PATCH` of deal items, and returned on every item.

Example `items` for two photos in `item_images`:

```json
[
  {"name": "Tomato", "description": "Freshly picked", "unit": "kg", "quantity": 100, "deal_price": "40.00", "image_index": 0},
  {"name": "Onion", "unit": "kg", "quantity": 50, "deal_price": "30.00", "image_index": 1}
]
```

### New errors

| Status | Message | When |
|---|---|---|
| 422 | `Each item image must be used by an item through image_index` | `image_index` points to no file, or a file in `item_images` is not used by any item |
| 404 | `This item has no photo` | removing a photo from an item that has none |

## Deals sold together (`purchase_mode`)

Base `/api/v1`. A deal's creator chooses how buyers order: `individual` (default, as today) or `all_together`, where a buyer orders every item of the deal, 1 of each per set. No new endpoints.

### Endpoint changes

| Endpoint | Change |
|---|---|
| `POST /deals` (multipart) | new optional field `purchase_mode`: `individual` or `all_together` |
| `PATCH /deals/{deal_id}` | accepts `purchase_mode`, while the deal is a draft |
| Every response with a deal, including `GET /deals/{deal_id}` and `GET /deals/explore` | returns `purchase_mode` |
| `POST /deals/{deal_id}/orders`, `POST /me/cart/checkout` | for an `all_together` deal, the order must have every item in the same quantity |

- For several sets, send every item with the number of sets as its `quantity`. There is no `sets` field.
- Add each item to the cart with `POST /me/cart/items`. An incomplete set is refused only at checkout.
- `GET /me/cart` and every cart response that returns the cart include `purchase_mode` on each entry of `deals`. For an `all_together` deal, keep its lines at the same quantity and make sure every item of the deal is in the cart; a missing item is also refused at checkout.
- Each item in the cart's `deals` has `remaining_quantity`, the same value as on the deal's items: how many can still be ordered, `null` for no limit. It does not subtract what is in the cart, and it can be lower than the line's `quantity` when others ordered in the meantime.
- The set price is the sum of the items' `deal_price`. The sets still available are the lowest `remaining_quantity` of the items, ignoring `null` (no limit).

### New errors

| Status | Message | When |
|---|---|---|
| 422 | `This deal is sold together. Order every item in the same quantity` | ordering or checking out with an item missing or with different quantities |
| 422 | `'<item name>' needs a deal_price because this deal is sold together` | submitting an `all_together` deal with an unpriced item |

## Deal joined and left notifications

Base `/api/v1`. The seller is now told when someone joins or leaves their deal. The seller is the business owner on a business deal, otherwise the deal's creator. Endpoints and their responses are unchanged.

| Notification type | Message | Sent when | Opens |
|---|---|---|---|
| `deal_joined` | `<name> joined your deal '<deal>'` | `POST /deals/{deal_id}/join` succeeds | the deal (`entity_type` `deal`, `entity_id` is the deal) |
| `deal_left` | `<name> left your deal '<deal>'` | `DELETE /deals/{deal_id}/join` succeeds | the deal |

They arrive like every other notification and follow the seller's `system_updates` setting. A participant list is at `GET /deals/{deal_id}/participants`.
