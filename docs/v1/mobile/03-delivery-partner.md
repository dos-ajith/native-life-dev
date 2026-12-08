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
