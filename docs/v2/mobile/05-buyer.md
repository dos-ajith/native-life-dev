# Mobile prompt: Buyer (v2)

Give a task section to the mobile developer or their coding assistant: "Update the app for this section. Use only the endpoints, fields and errors listed; ask the backend team if something is missing."

## V2-BU-1: Seller rating

Base `/api/v1`, Bearer token. Buyers can now rate the seller of an individual deal. No new endpoints: `subject_type` has a new value, `seller`.

### What changed

| Endpoint | Change |
|---|---|
| `GET /me/orders/{order_id}/ratings` | Can include an entry with `subject_type: "seller"`; `target_id` and `target_name` are the person who created the deal |
| `POST /me/orders/{order_id}/ratings` | Accepts `subject_type: "seller"`, with the same `score` and `comment` as the other types |
| `GET /me/received-ratings` | A seller's list can include `seller` reviews; `?subject_type=seller` filters them |
| `POST /me/received-ratings/{rating_id}/report` | Works for `seller` reviews too |

### When the seller entry appears

| Order | Entry |
|---|---|
| Deal created by a person | `seller` |
| Deal of a business | `business` only, as before; there is no `seller` entry |
| Cancelled after a failed delivery | `seller` with `low_only: true` (1 or 2 stars) |
| The buyer created the deal | No `seller` entry |

### What the backend needs from the app

- Add the label "Seller" for `seller` on the order rating screen, and in the "Reviews I received" list and its filter.
- Show only the entries the `GET` returns; do not work out in the app who can be rated.
- Require text for 1 or 2 stars, as for the other types.
- Make sure the app does not fail on a `subject_type` it does not know.

### Errors

No new messages. These now also apply to `seller`:

| HTTP | Message | When |
|---|---|---|
| 422 | `There is nothing of this type to rate on this order` | `seller` sent for a business deal |
| 422 | `Give a reason for a low rating` | 1 or 2 stars without text |
| 422 | `Only a low rating can be given after a failed delivery` | 3 to 5 stars after a failed delivery |
| 422 | `You cannot rate yourself` | The buyer created the deal |
| 409 | `You have already rated this for this order` | Second seller rating for the order |
