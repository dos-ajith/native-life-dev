# Mobile prompt: Native Admin

Give this file to the mobile developer or their coding assistant: "Update the app for the task section below. Use only the endpoints, fields and errors listed; ask the backend team if something is missing."

## NA-1: Escalation queue

When nobody accepts a deal, an admin can now submit the creator's draft again on their behalf. The escalation queue itself (`/admin/escalations`) is for the admin panel, not the app. No new app endpoints, no new request fields, no new errors.

### New notifications

| `type` | Sent to | `entity_type`, `entity_id` | Open |
|---|---|---|---|
| `deal_resubmitted_by_admin` | the deal's creator: an admin submitted the deal again | `deal`, the deal id | the deal |
| `delivery_run_escalated` | the village's Native Admin, or Super Admins | `delivery_route`, the route id | nothing to do in the app |

### What changed

- A deal in `draft` can move to `pending_acceptance` without the creator doing anything. The creator can then no longer edit it, as after their own submit. If nobody accepts, it returns to `draft` with the same notifications as today.
- An instant order or a route run that nobody accepted can be offered to Delivery Partners again by an admin. Partners see a normal offer.

### What the backend needs from the app

| When | Call | Send |
|---|---|---|
| The creator receives or taps `deal_resubmitted_by_admin` | `GET /deals/{deal_id}` and show the new `status` | nothing |
| The creator has the draft open for editing and that notification arrives | load the deal again and leave the edit screen | nothing |

## NA-2: Reported reviews

A person who was rated can now read the reviews they received and report one to an admin. This is for business owners, deal sellers, Promoters and Delivery Partners. The admin side (`/admin/rating-reports`) is for the admin panel, not the app.

### New endpoints

| Method and path | Use |
|---|---|
| `GET /me/received-ratings` | reviews the signed-in user received, newest first. Query: `subject_type` (`business`, `deal`, `promoter`, `delivery_partner`, optional), `page`, `page_size` |
| `POST /me/received-ratings/{rating_id}/report` | report one review. Body: `reason` (required, up to 500 characters). Returns 201 and the review |

Both return the same review fields:

- `id`, `subject_type`, `target_id`, `target_name` (the business, deal or person rated), `score`, `created_at`.
- `comment`: the text, or null when there is none or an admin hid it. `comment_hidden` is true when it was hidden.
- `invalid`: true when an admin marked the review invalid; it no longer counts in the average.
- `report`: null until the user reports it, then `status` (`open`, `resolved`), `reason`, `reported_at`, `outcome` (`upheld`, `dismissed` or null), `resolved_at`, `resolution_note`.

The buyer's name and the order number are not returned. Do not show or guess them.

### New errors on reporting

| Code | Message | When |
|---|---|---|
| 404 | Rating not found | the review is not about this user |
| 409 | You have already reported this review | each review can be reported once, also after it was dismissed |
| 422 | This rating is already marked invalid | nothing left to report |
| 422 | Validation failed | `reason` is blank or too long |

### New notifications

| `type` | Sent to | `entity_type`, `entity_id` | Open |
|---|---|---|---|
| `rating_report_upheld` | the person who reported: the admin accepted the report | `rating`, the rating id | the received reviews list |
| `rating_report_dismissed` | the person who reported: the review stays as it is | `rating`, the rating id | the received reviews list |
| `rating_reported` | the village's Native Admin, or Super Admins | `rating_report`, the report id | nothing to do in the app |

### What the backend needs from the app

| When | Call | Send |
|---|---|---|
| The user opens "Reviews I received" | `GET /me/received-ratings` | `subject_type` to show one kind only |
| The user reports a review | `POST /me/received-ratings/{rating_id}/report` | `reason` |

Show the report button only when `report` is null and `invalid` is false.

## NA-3: Delivery Partner management

An admin can now suspend a Delivery Partner and reactivate them, always with a reason. This changes the Delivery Partner screens. The admin side (`/admin/delivery-partners`) is for the admin panel, not the app.

A suspended partner is taken offline at once, gets no new offers and cannot go online. Work they already accepted (an instant order, a parcel to return, a route run) stays theirs and is finished with the same calls as today. An offer they had not answered moves to the next partner.

### Changed endpoints

| Method and path | Change |
|---|---|
| `GET /me/courier/availability` | new field `suspension_reason`: the admin's reason while the partner is suspended, otherwise null |
| `PUT /me/courier/availability` | new 403 while suspended (below) |

### New error

| Code | Message | When |
|---|---|---|
| 403 | You are suspended as a Delivery Partner and cannot go online | a suspended partner tries to go online |

### New notifications

| `type` | Sent to | `entity_type`, `entity_id` | Open |
|---|---|---|---|
| `delivery_partner_suspended` | the partner, with the reason | `user`, the partner's id | the Delivery Partner home |
| `delivery_partner_reactivated` | the partner, with the admin's note | `user`, the partner's id | the Delivery Partner home |

### What the backend needs from the app

| When | Call | Send |
|---|---|---|
| The partner home opens, or one of the two notifications arrives | `GET /me/courier/availability` | nothing |
| `suspension_reason` is not null | show it, hide "Go online", keep the jobs already accepted open | nothing |
| The partner is reactivated | `PUT /me/courier/availability` when they choose to go online; they are not put online automatically | as today |

While a suspended partner finishes an instant order, the buyer sees no live location, as when a partner goes offline.
