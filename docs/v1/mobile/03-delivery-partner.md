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
