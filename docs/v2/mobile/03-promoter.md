# Mobile prompt: Promoter (v2)

Give a task section to the mobile developer or their coding assistant: "Update the app for this section. Use only the endpoints, fields and errors listed; ask the backend team if something is missing."

## V2-PR-1: Automatic publishing

Base `/api/v1`, Bearer token. A deal goes live by itself once both the Promoter and the Business have accepted. The Promoter no longer taps Publish.

### What changed

| Endpoint | Change |
|---|---|
| `POST /deals/{deal_id}/accept` | If no Business still has to agree, the deal is published at once: `data.status` is `published`, `message` is `Deal accepted and published`. Otherwise `data.status` is `in_review` and `message` is `Deal accepted. It is published as soon as a nearby business agrees to take part` |
| `POST /me/participation-requests/{deal_id}/accept` (Business) | If the Promoter already accepted, the deal is published in the same call: `data.status` is `published` |
| `POST /deals/{deal_id}/publish` | Only for deals that were already `in_review` with a Business before this release. New deals never need it |
| `GET /me/notifications` | New `type` `deal_auto_published` for the Promoter, `entity_type` `deal`: the Business agreed and the deal is now live. Open the deal |

### What the backend needs from the app

- After Accept, read `data.status`: show "Published" for `published`, and "Waiting for the business" for `in_review`.
- In Accepted deals, show `in_review` as "Waiting for the business". Show the Publish button only when the deal has `business` or `participating_business` set; otherwise hide it.
- The route switch (`PUT /deals/{deal_id}/route-delivery`) still works only while the deal is `in_review`.

### New errors

| HTTP | Message | When |
|---|---|---|
| 422 | `valid_until must be in the future` | Accept would publish a deal whose end time has passed |
