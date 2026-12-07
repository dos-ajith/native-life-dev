# Individual User — tasks

Step 1. Flows: [workflow.md](workflow.md). Status: [progress.md](../progress.md).

## Exists today

- Deal explore, join, cart, checkout with instant, route and self pickup, online and cash payment.
- Deal creation and submission; pickup location is free text.
- Bookings with cancellation policy and admin-processed refunds (packages plugin).
- Post visibility `public` / `private`, where private applies to community posts.
- No rating model and no representative on an order.

## Tasks, in order

| ID | Flow | Task | Needs |
|---|---|---|---|
| IU-1 | 2B | **Pinned deal hub.** Map point on the deal; individual deals default to current GPS, business deals to the business location when it has one. | — |
| IU-2 | 2B | **Deal delivery options.** The creator can offer instant, route and self pickup; the Promoter can add or remove options when accepting. Self pickup buyers collect from the pinned location. | [Q8](../open-questions.md) |
| IU-3 | 2A | **Rating model.** Ratings of deals, Promoters, Delivery Partners and Businesses, tied to a completed order, reason required for low ratings; text can be hidden and a rating marked invalid. | — |
| IU-4 | 2A | **Rate and review** after a completed order or a poor experience. | IU-3 |
| IU-5 | 2D | **Booking rating** after a completed booking. | IU-3, [Q9](../open-questions.md) |
| IU-6 | 2A | **Representative order.** Name another registered user at checkout; delivery goes to their address; they get the OTP and live tracking, also for self pickup; both are notified. | — |
| IU-7 | 2C | **Post visibility.** Public to all villages, private to the creator's primary village, without breaking community post privacy. | [Q7](../open-questions.md) |

## Parts of these flows built in later steps

| Part | Step |
|---|---|
| 2A: Delivery Partner offers, buyer choices when nobody is left | [Delivery Partner](../03-delivery-partner/tasks.md) |
| 2B: parallel Promoter request | [Promoter](../02-promoter/tasks.md) |
| 2B: Business participation, parallel submission, hub move | [Business](../04-business/tasks.md) |
