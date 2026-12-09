# Mobile prompt: Promoter

Give this file to the mobile developer or their coding assistant: "Update the app for the task section below. Use only the endpoints, fields and errors listed; ask the backend team if something is missing."

## PR-1: Publication settings

No mobile change: this adds admin settings and a read-only admin endpoint only.

## PR-2: Ranking service

No mobile change: internal Promoter ranking, with no new or changed endpoints.

## PR-3: One-at-a-time offers

No mobile change: internal offer handling, with no new or changed endpoints. It reaches the app with PR-7.

## PR-4: Timeout processing

No mobile change: a server job that moves unanswered requests on, with no new or changed endpoints. It reaches the app with PR-7.

## PR-5: Escalations

No mobile change: admins only get a new `deal_publication_escalated` notification (entity is the deal), with no new or changed endpoints. It is first sent with PR-7.

## PR-6: Saved location

Base `/api/v1`, Bearer token. New screen for verified Promoters: a map pin they set once and can change. From PR-7, publication requests go only to Promoters with a saved location.

### New endpoints

| Endpoint | Body | Returns |
|---|---|---|
| `GET /me/promoter-location` | — | `{latitude, longitude, label, updated_at}`, or `data: null` when not set |
| `PUT /me/promoter-location` | `{"latitude": 10.8505, "longitude": 76.2711, "label": "Home"}`; `label` optional (max 100), omit or `null` to clear | the saved location; creates or replaces it |

Errors: HTTP 403 `Only a verified Promoter can set a saved location` (not a Promoter, or verification pending); HTTP 422 for a missing coordinate, latitude outside -90..90, longitude outside -180..180, or a blank label.

### What the backend needs from the app

| When | Call | Send |
|---|---|---|
| Verified Promoter opens the profile | `GET /me/promoter-location` | — ; if `data` is `null`, prompt them to set a location, because they get no publication requests without one |
| Promoter places or moves the pin | `PUT /me/promoter-location` | the pin's `latitude` and `longitude`, and the optional `label` |

## PR-7: Nearest-Promoter publication requests

Base `/api/v1`, Bearer token. A submitted deal now goes to **one Promoter at a time**: the nearest verified Promoters by saved location (PR-6), within the admin's max distance, ranked by distance, rating and how often they answer in time. Each Promoter gets a limited time to answer (admin setting, default 30 minutes). If they decline or time out, it moves to the next. Same endpoints as before.

### What changed

| Endpoint | Change |
|---|---|
| `POST /deals/{deal_id}/submit` (creator) | `invited_count` is now `1` (sent to a Promoter) or `0`. With `0` the deal comes back as `status: "draft"` and message `No Promoter nearby could take this deal, so it is back in your drafts` |
| `GET /me/deal-invitations` (Promoter) | lists the request offered to you; each item has a new `expires_at`, when your turn ends. Use it for the countdown instead of `deal.acceptance_deadline` |
| `POST /deals/{deal_id}/accept` | publishes the deal if it is offered to you and your turn has not ended |
| `POST /deals/{deal_id}/decline` | passes the request on at once |
| `POST /deals/{deal_id}/invitations/refresh` | 409 for newly submitted deals; hide the button when `deal.acceptance_deadline` is `null` |

New errors:
- HTTP 404 `You have not been invited to accept this deal`: accept or decline while the request is with another Promoter.
- HTTP 409 `This request is no longer open`: accept or decline after your turn ended.
- HTTP 409 `This deal is offered to one nearby Promoter at a time, so invitations cannot be refreshed`.

New notifications: `deal_acceptance_requested` (existing type) now reaches one Promoter at a time. `deal_returned_to_draft` goes to the creator when nobody accepted (entity is the deal).

### What the backend needs from the app

| When | Call | Send |
|---|---|---|
| Promoter opens a `deal_acceptance_requested` notification | `GET /me/deal-invitations` | — ; show the countdown from `expires_at` and refresh the list when it reaches zero |
| Promoter accepts | `POST /deals/{deal_id}/accept` | optional `{"delivery_options": [...]}` as before |
| Creator gets `deal_returned_to_draft`, or submit returns a draft | — | open the deal in drafts so they can edit and submit again |

## PR-8: Review, edit and publish

Base `/api/v1`, Bearer token. Accepting a publication request no longer publishes the deal. It moves to a new status, `in_review`, held by that Promoter with no time limit, until they publish it. This replaces the PR-7 notes on accept.

### What changed

| Endpoint | Change |
|---|---|
| `POST /deals/{deal_id}/accept` | **no body**; `delivery_options` is ignored. Returns the deal as `in_review` (`Deal accepted. Review it and publish when ready`). Deals submitted before PR-7 still publish at once |
| `PUT /deals/{deal_id}/route-delivery` (new) | `{"enabled": true}` or `false`; only the reviewing Promoter, only while `in_review`. The only thing they can edit. Returns the deal |
| `POST /deals/{deal_id}/publish` (new) | no body; only the reviewing Promoter. Returns the published deal |
| Every deal response | new status value `in_review`; new field `reviewer` (`creator`-shaped object while `in_review`, otherwise `null`) |
| `GET /me/accepted-deals` | now includes deals still `in_review`; `status=in_review` filters them |
| `POST /deals/{deal_id}/cancel` (creator) | also allowed while `in_review` |

New errors:
- HTTP 403 `Only the Promoter reviewing this deal can do this`.
- HTTP 409 `This deal is not awaiting review`: already published or cancelled.
- HTTP 422 `Route delivery is the only delivery option on this deal`: switching route off would leave none.
- HTTP 422 on publish when the deal's end date has passed.

Notification `deal_published` now reaches the creator at publish, not at accept.

### What the backend needs from the app

| When | Call | Send |
|---|---|---|
| Promoter accepts | `POST /deals/{deal_id}/accept` | nothing; remove the delivery option picker and open the review screen |
| Promoter toggles route delivery | `PUT /deals/{deal_id}/route-delivery` | `{"enabled": true/false}` |
| Promoter taps Publish | `POST /deals/{deal_id}/publish` | nothing |
| Creator views an `in_review` deal | — | show "Being reviewed by `reviewer.name`" and keep Cancel |

## PR-9: Own business deals

Base `/api/v1`, Bearer token. No new endpoints or errors. A Promoter's deal for **someone else's** business is always pinned to that business's location. A Promoter's deals still publish on submit, and the business owner can still block them.

### What changed

| Endpoint | Change |
|---|---|
| `POST /deals`, `PATCH /deals/{deal_id}`, `POST /deals/{deal_id}/submit` | when `business_id` belongs to another user and the business has a location, `pickup_latitude` and `pickup_longitude` are ignored; the response carries the business location |

Owners creating a deal for their own business can still choose another pin. A business with no saved location uses the coordinates you send.

### What the backend needs from the app

| When | Call | Send |
|---|---|---|
| Promoter picks a business with `is_mine: false` (from `GET /deals/promotable-businesses`) | `POST /deals` | no pickup coordinates needed; hide or lock the map pin and show the pin from the response. If submit says to pin the location, the business has none, so let the Promoter pin it |

## PR-10: Retire old deal settings

Base `/api/v1`, Bearer token. One endpoint is removed. No new endpoints, fields or errors.

### What changed

| Endpoint | Change |
|---|---|
| `POST /deals/{deal_id}/invitations/refresh` | **removed**; it now returns 404. This replaces the PR-7 note on it |

Deals submitted before PR-7 are unchanged otherwise: their invitations stay in `GET /me/deal-invitations` and can be accepted or declined until `expires_at`.

### What the backend needs from the app

| When | Call | Send |
|---|---|---|
| Creator views a `pending_acceptance` deal | — | remove the "Refresh invitations" button, including for older deals |

## Accepted Promoter on a deal

| Endpoint | Change |
|---|---|
| Every deal response, including `GET /deals/{deal_id}` | new field `promoter` (`creator`-shaped object): the Promoter who accepted the deal, in every status after acceptance; `null` until someone accepts. `reviewer` is unchanged |

### What the backend needs from the app

| When | Do |
|---|---|
| Deal detail with a `promoter` | show "Accepted by `promoter.name`" |
