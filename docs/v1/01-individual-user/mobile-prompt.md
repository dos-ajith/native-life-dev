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
