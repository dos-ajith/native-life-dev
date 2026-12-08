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
