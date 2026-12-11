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
