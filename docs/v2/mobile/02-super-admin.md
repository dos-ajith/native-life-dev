# Mobile prompt: Super Admin (v2)

Give a task section to the mobile developer or their coding assistant: "Update the app for this section. Use only the endpoints, fields and errors listed; ask the backend team if something is missing."

## V2-SA-1: Seller verification review

Admins now review seller and farm fresh verifications in the admin panel. The app has no new endpoints to call; the seller gets the result as a notification.

### What changed

| Endpoint | Change |
|---|---|
| `GET /me/notifications` | New `type` values for the seller, listed below |
| `GET /me/seller-verification`, `GET /me/farm-verification` | `status` now really becomes `approved` or `needs_change` (with `review_note`) |

| `type` | `entity_type` | Open |
|---|---|---|
| `seller_verification_approved`, `seller_verification_needs_change` | `seller_verification` | Seller verification screen |
| `farm_verification_approved`, `farm_verification_needs_change` | `farm_verification` | Farm fresh verification screen |

`message` is ready to show and includes the admin's note when a change is needed. Reload the screen's data when one of these arrives. The push message carries the same `type` and `entity_type`.

`seller_verification_submitted` and `farm_verification_submitted` go to admins only.

### What the backend needs from the app

Nothing new. After `needs_change`, the seller fixes the request and sends it again with the existing submit endpoint. No new errors.

## V2-SA-2: Held deals

Base `/api/v1`, Bearer token. A deal delivered by the creator or directly by a Delivery Partner, from a seller whose recent ratings are low, now waits for an admin instead of being refused. The admin publishes it or sends it back to draft with a reason in the admin panel. The app only shows the new status and notifications.

### What changed

| Endpoint | Change |
|---|---|
| `POST /deals/{deal_id}/submit` | For a low-rated seller's `deal_creator` or `delivery_partner` deal: 200, `data.deal.status` is `held_for_review` |
| Every response with a full deal, `GET /me/deals?status=` | New `status` value `held_for_review` |
| `POST /deals/{deal_id}/cancel` | Also works while the deal is `held_for_review` |
| `GET /me/notifications` | New `type` values for the seller, listed below |

The V2-DC-8 error `Your recent ratings are low, so this deal needs an admin review before it goes live...` is gone.

| `type` | `entity_type` | Open |
|---|---|---|
| `deal_review_published` | `deal` | The deal; it is now `published` |
| `deal_review_rejected` | `deal` | The draft; `metadata.response_note` holds the admin's reason |

### What the backend needs from the app

- After submit, if `data.deal.status` is `held_for_review`, show `message` (`Your recent ratings are low, so an admin reviews this deal before it goes live. You are told when it is published or sent back`) and no "waiting for a Promoter or Business" state.
- In My deals, label `held_for_review` as, for example, "Waiting for admin review", with only Preview and Cancel deal. It cannot be edited until it is sent back.
- When the deal comes back as a draft, show the reason from the `deal_review_rejected` notification. The seller can edit and submit again; while the ratings are still low it is held again.

### New errors

None for the app.
