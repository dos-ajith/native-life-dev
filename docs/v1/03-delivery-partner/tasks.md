# Delivery Partner — tasks

Step 3. Flows: [workflow.md](workflow.md). Status: [progress.md](../progress.md).

"Delivery Partner" is the product name. Existing code calls this `courier` and `delivery_team`.

## Exists today

- `delivery-team` role: accounts created by a Promoter, not requestable.
- Courier endpoints under `/me/courier`: routes, stops, start, complete, fail, finish, proof, attempt photos, cash.
- Run start needs a vehicle on the route; finish needs all stops closed, not a cash handover.
- Route stops are delivery requests, already ordered from start to end.
- Live location per route, handover OTP, courier earnings, per-delivery pay, cash handover recorded by the Promoter.

## Tasks, in order

| ID | Flow | Task | Needs |
|---|---|---|---|
| DP-1 | 4A | **Role.** Delivery Partner requestable through role upgrade, with approval settings and permissions. | [Q1](../open-questions.md) |
| DP-2 | 4A | **Own vehicle and documents.** Vehicle details, documents and driving licence; verification status, rejection reason, re-upload. | DP-1 |
| DP-3 | 4A | **Admin review** of requests and documents, by a Native Admin for their villages or a Super Admin. New permission. | DP-2 |
| DP-4 | 4B | **Delivery settings.** Service radius, offer timeout, auto-offline minutes, rate per km, cash-in-hand limit. | PR-1 |
| DP-5 | 4B | **Go online / offline.** Verified partners only; live GPS; auto-offline. | DP-3, DP-4, PR-4 |
| DP-6 | 4B | **Eligibility and ranking.** Online, free, within radius; instant respects the cash limit; route needs native place equal to the route village. | DP-5, PR-2 |
| DP-7 | 4C | **Instant offers.** One at a time; locked on accept; cancel behaviour; deal orders and direct shop orders. | DP-6, PR-3, PR-5, [Q10](../open-questions.md) |
| DP-8 | 2A | **Buyer choices when nobody is left.** Re-request, self pickup, or cancel with full refund if paid online. | DP-7 |
| DP-9 | 4C | **Pickup code.** Partner shows it, business confirms, order becomes "picked up", buyer notified. | DP-7 |
| DP-10 | 4C | **Failed instant delivery.** Attempt with reason and photo, return to pickup point, trip paid. | DP-9 |
| DP-11 | 3C | **Route with start and end only.** Remove courier and vehicle from route create and update. | [Q4](../open-questions.md) |
| DP-12 | 3C | **Automatic stops.** Route orders join the next run without Promoter acceptance; Promoters stop handling delivery requests. | DP-11, [Q5](../open-questions.md) |
| DP-13 | 3C | **Route run offers.** Offer a run, assign on accept, move the courier from route to run; Promoter sees the partner and run state, and can retry when nobody accepts. | DP-6, DP-12, [Q6](../open-questions.md) |
| DP-14 | 4D | **Run flow.** Start without a route-level vehicle; Promoter receives the cash before the run is finished. | DP-13, [Q2](../open-questions.md) |
| DP-15 | 4E | **Distance in km.** Route length for a run; pickup to drop for instant. | DP-7, DP-13 |
| DP-16 | 4E | **Pay per km** from the admin rate, replacing per-delivery pay. | DP-4, DP-15, [Q10](../open-questions.md) |
| DP-17 | 4E | **Dues and limits.** Instant cash dues netted at payout, online payment of the balance, cash-in-hand limit, statement. | DP-16 |
| DP-18 | — | **Remove the Delivery Team.** Team endpoints, Promoter vehicles, courier pay field, admin team permissions. | DP-17 |
| DP-19 | 4B | **Offer again when a partner comes online.** Same-day instant orders that expired with nobody online are searched again when a partner goes online; the buyer is told the order is waiting for a partner. | DP-8, [Q55](../open-questions.md) |
