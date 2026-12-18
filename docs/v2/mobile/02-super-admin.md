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
