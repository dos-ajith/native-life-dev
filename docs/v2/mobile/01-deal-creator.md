# Mobile prompt: Deal creator (v2)

Give a task section to the mobile developer or their coding assistant: "Update the app for this section. Use only the endpoints, fields and errors listed; ask the backend team if something is missing."

## V2-DC-1: Verification request

Base `/api/v1`, Bearer token. An individual seller sends business details, proof documents and a payout account for review. Creating deals is not blocked yet; that comes with V2-DC-3.

### New endpoints

| Endpoint | Use |
|---|---|
| `GET /me/seller-verification` | Status and everything saved; works before anything is started |
| `PUT /me/seller-verification` (JSON) | Save `business_name` (max 150), `address_line` (max 255), `latitude`, `longitude`; all required |
| `POST /me/seller-verification/documents` (multipart) | Add one proof in `file`: JPG, PNG, WebP or PDF, max 10 MB, up to 5 documents |
| `GET /me/seller-verification/documents/{document_id}` | Download the file; needs the Bearer token |
| `DELETE /me/seller-verification/documents/{document_id}` | Remove a document |
| `POST /me/seller-verification/submit` | Send for review, or resend after a change; no body |

All except the download return the same `data`: `is_required`, `status`, `business_name`, `address_line`, `latitude`, `longitude`, `documents[]` (`id`, `file_name`, `content_type`, `file_size_bytes`, `created_at`), `payout_account` (as in `GET /me/payout-account`, or `null`), `missing[]`, `review_note`, `submitted_at`.

### Status

| `status` | Show |
|---|---|
| `unsubmitted` | The form; `missing` lists what is left: `details`, `document`, `payout_account` |
| `pending` | Read only, being reviewed |
| `needs_change` | `review_note` and the form with everything kept; fix it and submit again |
| `approved` | Read only, verified seller |

`is_required` is `false` for an approved Promoter: hide the form. Deals for a verified business do not need it either.

### What the backend needs from the app

- Details and documents can be saved in any order before submitting.
- Save the bank account or UPI ID with the existing `PUT /me/payout-account`. Either one is enough.

### New errors

| HTTP | Message | When |
|---|---|---|
| 422 | `Add these before sending for verification: ...` | Submit with items missing |
| 422 | `You can add up to 5 documents` | Sixth document |
| 422 | `Document must be a JPEG, PNG, WebP, or PDF file` or `Document must be 10MB or smaller` | File refused |
| 409 | `Your seller verification is being reviewed and cannot be changed now` | Any change or submit while `pending` |
| 409 | `You are already a verified seller` | Any change or submit after approval |
| 409 | `You are a verified Promoter; seller verification is not needed` | Submit by an approved Promoter |
| 404 | `Document not found` | Wrong or deleted `document_id` |

## V2-DC-2: Farm fresh verification

Base `/api/v1`, Bearer token. Optional: a seller needs it only to offer pre-booking on a bulk deal (V2-DC-5). It is separate from the seller verification, with its own status; send both together, or this one later.

### New endpoints

| Endpoint | Use |
|---|---|
| `GET /me/farm-verification` | Status and everything saved; works before anything is started |
| `PUT /me/farm-verification` (JSON) | Save the farm location: `latitude`, `longitude` |
| `POST /me/farm-verification/files` (multipart) | Add one `file` with its `document_key` (see V2-SA-4) |
| `GET /me/farm-verification/files/{file_id}` | Download a document; needs the Bearer token |
| `DELETE /me/farm-verification/files/{file_id}` | Remove a document |
| `POST /me/farm-verification/submit` | Send for review, or resend after a change; no body |

All except the download return the same `data`: `status`, `latitude`, `longitude`, `documents[]` (`id`, `file_name`, `content_type`, `file_size_bytes`, `created_at`), `missing[]`, `review_note`, `submitted_at`.

`status` works as in V2-DC-1: `unsubmitted`, `pending` (read only), `needs_change` (show `review_note`; everything is kept), `approved` (read only). `missing` can contain `location`, `document`.

### What the backend needs from the app

- The farm location and every required document before submitting, saved in any order.

### New errors

| HTTP | Message | When |
|---|---|---|
| 422 | `Add these before sending for farm fresh verification: ...` | Submit with items missing |
| 409 | `Your farm fresh verification is being reviewed and cannot be changed now` | Any change or submit while `pending` |
| 409 | `Your farm is already verified` | Any change or submit after approval |
| 404 | `File not found` | Wrong or deleted `file_id` |

## V2-DC-3: Only verified sellers create deals

Base `/api/v1`, Bearer token. Creating and submitting a deal is now refused until the seller is verified and has a payout account. No new endpoints or fields.

### What changed

| Endpoint | Change |
|---|---|
| `POST /deals` | Refused when the seller check below fails; nothing is saved |
| `POST /deals/{deal_id}/submit` | Same check, also for older drafts and deals that returned to draft |
| `POST /ai/ask` | When the user starts or continues a deal and the check fails, `answer` is the error message below, with no next step and no deal created |

### The seller check

| Deal | Needs |
|---|---|
| Without `business_id` | Seller verification `approved` (a verified Promoter does not need it), and the user's own bank account or UPI ID |
| With `business_id` | A verified business that has its own bank account or UPI ID, whoever creates the deal |

Editing and deleting drafts, published deals, deals in review and their orders work as before.

### What the backend needs from the app

- Before opening the create form for a deal without a business, read `GET /me/seller-verification`. If `is_required` is `true` and `status` is not `approved`, show the seller verification screen instead. If `payout_account` is `null`, ask for it with `PUT /me/payout-account`.
- A business owner saves the business's account with the existing `PUT /businesses/{business_id}/payout-account`. A Promoter creating a deal for another owner's business cannot add it; ask the owner.

### New errors

On `POST /deals` and `POST /deals/{deal_id}/submit`:

| HTTP | Message | Open |
|---|---|---|
| 403 | `Complete your seller verification before creating or submitting a deal` | Seller verification screen |
| 422 | `Add your bank account or UPI ID before creating or submitting a deal` | Payout account screen |
| 422 | `The business has no bank account or UPI ID yet. Its owner must add it before deals can be created or submitted for it` | Business payout account, for the owner only |
| 422 | `This business must be verified before deals can be sold for it` | Show the message |

## V2-DC-4: Deal type

Base `/api/v1`, Bearer token. The seller chooses Deal or Bulk deal when creating a deal. `deal_type` replaces the category choice: its values are `deal` and `bulk_deal`.

### What changed

| Endpoint | Change |
|---|---|
| `POST /deals` (multipart) | New `deal_type`, required. `category_id` is no longer needed |
| `PATCH /deals/{deal_id}` (JSON) | New optional `deal_type`; drafts only, like the other fields |
| `GET /deals/explore` | New optional filter `deal_type`; leave it out for all deals |
| Every response with a full deal | New `deal_type`. `category` is still returned and follows the type |
| `POST /ai/ask` | The assistant asks for the type instead of the category: `next_step.field` is `deal_type` (was `category_id`), with options `deal` and `bulk_deal`. Send the option's `prompt` as before |

### What the backend needs from the app

- Show the Deal or Bulk deal choice at the start of the create form, and send `deal_type`. Remove the category picker and stop loading `GET /categories?parent_slug=deals`.
- Use `deal_type` for the Explore filter and for labels instead of the category.
- If both `deal_type` and `category_id` are sent, `category_id` is ignored. App versions that send only `category_id` keep working; the type is taken from the category.

### New errors

| HTTP | Message | When |
|---|---|---|
| 422 | `Validation failed`, with `Choose a deal type: deal or bulk deal` in `errors[]` | `POST /deals` without `deal_type` and `category_id` |
| 422 | `Deals cannot be created yet. Please contact support` | Deal categories are not set up on the server; show the message |

## V2-SA-4: Verification document lists

Base `/api/v1`, Bearer token. An admin now decides which documents a seller uploads for seller and farm fresh verification, so do not hard-code them. This replaces the single proof document in V2-DC-1 and V2-DC-2.

### What changed

| Endpoint | Change |
|---|---|
| `GET /me/seller-verification`, `GET /me/farm-verification` | New `required_documents[]`: `key`, `label`, `hint`, `required`, `formats` (`pdf`, `jpg`, `png`), `max_size_mb`, `max_files`. New `missing_documents[]`: keys of required documents not uploaded yet |
| `POST /me/seller-verification/documents` (multipart) | New required `document_key`, sent with `file` |
| `POST /me/farm-verification/files` (multipart) | New required `document_key`, sent with `file` |
| Every verification response | Each uploaded document has `document_key` |

### What the backend needs from the app

- Draw one upload field per item in `required_documents`, in the order given, and send its `key` as `document_key`. Mark `required` ones; `hint` can be `null`.
- Limit the file picker to `formats`, `max_size_mb` and `max_files`. WebP is no longer accepted.
- The list can be empty. `missing` still contains `document` while a required document is missing.
- The farm location is still needed.
- An approved seller stays approved when the list changes.
- An uploaded document whose key is no longer in the list can still be shown and deleted.

### New errors

| HTTP | Message | When |
|---|---|---|
| 422 | `Validation failed` | A document sent without `document_key` |
| 422 | `This verification does not ask for a document with the key '...'` | Unknown or removed key; reload the list |
| 422 | `<label>: you can add up to N file(s)` | Over `max_files` |
| 422 | A message with the label and the allowed formats or size | File refused |
| 422 | `Add these before sending for verification: ...` | Submit with items missing; documents are listed by label |

## V2-DC-5: Pre-booking

Base `/api/v1`, Bearer token. On a bulk deal, a farm fresh verified seller can let buyers order before the start date.

### What changed

| Endpoint | Change |
|---|---|
| `POST /deals` (multipart) | New optional `pre_booking_enabled`, default `false` |
| `PATCH /deals/{deal_id}` (JSON) | New optional `pre_booking_enabled`; drafts only |
| Every response with a full deal | New `pre_booking_enabled` |
| Join, cart and order endpoints | Work before `starts_at` when `pre_booking_enabled` is `true`. Other deals still answer `This deal has not started yet` |
| `GET` eligible routes for a deal | `delivery_date` is after the deal starts |

### What the backend needs from the app

- Show the pre-booking option only when `deal_type` is `bulk_deal`.
- When the seller turns it on, read `GET /me/farm-verification`. If `status` is `approved`, continue. Otherwise open the farm fresh verification screen, or let the seller turn pre-booking off and continue. While it is `pending`, say it is being reviewed.
- Keep the half-filled deal form while the seller verifies the farm.
- Buyers: before `starts_at`, show "Pre-book" instead of "Join" or "Order". Payment works as for a normal order.
- Sellers: disable confirming an order until the deal starts. Delivery and pickup follow the confirmation.

### New errors

| HTTP | Message | When |
|---|---|---|
| 403 | `Complete your farm fresh verification before offering pre-booking` | Create, edit or submit with pre-booking on and no approved farm |
| 422 | `Pre-booking is only available on a bulk deal` | Pre-booking on a normal deal, or changing such a deal to `deal` without turning it off |
| 422 | `This is a pre-booked order. You can confirm it once the deal starts` | Seller confirms an order before the deal starts |

## V2-DC-11: Submit verification in one request

Base `/api/v1`, Bearer token. One request saves the seller details and documents and sends them for review, with farm fresh verification as an optional part. Nothing is saved if any part is refused. The separate save, upload and submit endpoints keep working.

### New endpoint

`POST /me/seller-verification/submit-all` (multipart)

| Field | Required | Notes |
|---|---|---|
| `business_name`, `address_line`, `latitude`, `longitude` | Yes | Same rules as `PUT /me/seller-verification`; send them on every resend too |
| `documents[<key>]` (file) | Every `required` key not uploaded yet | `key` from `required_documents` of `GET /me/seller-verification`, for example `documents[seller_proof]`. Repeat the field for more files |
| `farm_latitude`, `farm_longitude` | Only with farm fresh | Send both |
| `farm_documents[<key>]` (file) | Only with farm fresh | `key` from `required_documents` of `GET /me/farm-verification` |

`data` is `{ "seller": ..., "farm": ... }`, the same objects as the two `GET` endpoints. `farm.status` stays as it was when no farm field is sent.

### Farm photos are no longer separate

This changes V2-DC-2 and V2-SA-4. Farm photos are asked for only if the admin adds them to the farm document list, and are then sent like any other document.

- `POST /me/farm-verification/files`: `kind` is gone and `document_key` is always required.
- `GET /me/farm-verification`: `photos[]` is gone, and `missing` no longer contains `photo`. Every file is in `documents[]`.
- Remove the fixed farm photo upload and draw only `required_documents`.

### What the backend needs from the app

- Save the payout account first with `PUT /me/payout-account`; it is not part of this form.
- Show farm fresh as an optional section. Send no farm field at all when it is off. If the seller turns it on but leaves it empty, stop in the app: the backend would treat it as not included.
- Show the farm section only while the farm `status` is `unsubmitted` or `needs_change`. If it is `pending` or `approved`, send no farm fields, or the whole request is refused.
- To resend after `needs_change`, use the same endpoint. New files for a key replace the old ones; anything not sent is kept.
- To add farm fresh after the seller is approved, or while the seller request is `pending`, use the `/me/farm-verification` endpoints.

### New errors

File and document errors are the same as in V2-SA-4.

| HTTP | Message | When |
|---|---|---|
| 422 | `Validation failed` | Seller details missing or invalid |
| 422 | `Add these before sending for verification: ...` | Seller documents or payout account missing |
| 422 | `Add these before sending for farm fresh verification: ...` | Farm fresh included but incomplete |
| 422 | `Send both the latitude and the longitude of the farm` | Only one farm coordinate sent |
| 409 | `Your seller verification is being reviewed and cannot be changed now`, `You are already a verified seller` or `You are a verified Promoter; seller verification is not needed` | The seller part cannot be sent now |
| 409 | `Your farm fresh verification is being reviewed and cannot be changed now` or `Your farm is already verified` | Farm fields sent when the farm part cannot change |

## V2-DC-6: Who delivers

Base `/api/v1`, Bearer token. The seller chooses who delivers the deal, and the delivery options follow from that choice.

### What changed

| Endpoint | Change |
|---|---|
| `POST /deals` (multipart) | New optional `delivered_by`, default `business`. `delivery_options` must fit it and has a new value `group` |
| `PATCH /deals/{deal_id}` (JSON) | New optional `delivered_by`; drafts only |
| `POST /deals/{deal_id}/submit` | Refused for now unless `delivered_by` is `business` |
| Every response with a full deal | New `delivered_by` and `route_requested`. `delivery_options` can be empty or contain `group` |

### Who delivers and its options

| `delivered_by` | Show | `delivery_options` |
|---|---|---|
| `business` | Stock at the Business | One or more of `instant`, `route`, `self_pickup` |
| `deal_creator` | I deliver it myself | One or both of `instant`, `group` (all orders together, when the deal ends or the minimum joiners are reached) |
| `delivery_partner` | Delivery Partner directly | Send none; delivery starts after the deal ends |

### What the backend needs from the app

- Ask "Who delivers?" in the create and edit forms, before the delivery options, and show only the options that fit.
- When `delivered_by` changes on a draft, send the new `delivery_options` in the same request. For `delivery_partner` they are cleared for you.
- Label `route` as a request, for example "Ask for route delivery". `route_requested` stays `true` when the Promoter switches route off; `delivery_options` shows what is really offered.
- Until the backend team says otherwise, let `deal_creator` and `delivery_partner` deals be saved as drafts only, and hide or disable submit.
- App versions that do not send `delivered_by` keep working as `business`.
- Deals made through the AI assistant are always `business`.

### New errors

On `POST /deals` these come as `Validation failed` with the text in `errors[]`; on `PATCH` and submit they are the `message`.

| HTTP | Message | When |
|---|---|---|
| 422 | `These delivery options do not fit who delivers the deal: ... Choose from: ...` | An option from another row of the table |
| 422 | `Choose at least one delivery option: ...` | `business` or `deal_creator` without options |
| 422 | `A deal delivered directly by a Delivery Partner has no delivery options to choose` | Options sent with `delivery_partner` |
| 422 | `Only deals with the stock at a Business can be submitted for now. You can keep this deal as a draft` | Submit when `delivered_by` is not `business` |

## V2-DC-7: Seller history check

Nothing changes in the app: the check runs inside the backend when a deal is submitted, and no endpoint, field or error changed.

## V2-DC-8: Publish without Promoter and Business

Base `/api/v1`, Bearer token. Deals delivered by the creator or directly by a Delivery Partner go live on submit, with no Promoter or Business.

### What changed

| Endpoint | Change |
|---|---|
| `POST /deals/{deal_id}/submit` | When `delivered_by` is `deal_creator` or `delivery_partner`, the deal is published straight away: `message` is `Deal published`, `data.deal.status` is `published`, `data.invited_count` is `0`. `business` deals work as before |

The V2-DC-6 refusal `Only deals with the stock at a Business can be submitted for now...` is gone.

### What the backend needs from the app

- Enable submit for `deal_creator` and `delivery_partner` deals. Label it, for example, "Submit and publish" for these.
- After submit, read `data.deal.status`: `published` means the deal is live now; show no "waiting for a Promoter or Business" state.
- If the seller's recent ratings are low, submit is refused (below) and the deal stays a draft. Show the message and keep the draft editable.
- The AI assistant now asks who delivers. Its `next_step` can have `field: "delivered_by"` with choices `deal_creator`, `business`, `delivery_partner`; the `delivery_options` choices that follow fit that answer and can include `group`. Show them as buttons as for the other steps.

### New errors

| HTTP | Message | When |
|---|---|---|
| 422 | `Your recent ratings are low, so this deal needs an admin review before it goes live. Admin review is not available yet; you can keep this deal as a draft` | Submit of a `deal_creator` or `delivery_partner` deal by a seller whose recent ratings average below 3 |
