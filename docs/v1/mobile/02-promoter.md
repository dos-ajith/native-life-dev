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
