# Deal creator: v2 tasks

Flow: [workflow.md](../workflow.md) · Status and build order: [progress.md](../progress.md) · Questions: [open-questions.md](../open-questions.md)

## Exists today

- Deals are created without seller verification. Businesses and roles have their own document review.
- Payout accounts (bank or UPI) exist per user and per business, separate from any verification.
- Delivery options are instant, route and self pickup. `min_joiners` is stored on a deal.
- Submitting asks a Promoter and a Business, one candidate at a time; if either search runs out the deal returns to draft and an escalation is raised.

## Tasks

| ID | Task | Needs |
|---|---|---|
| V2-DC-1 | **Verification request.** Upload documents, link a bank account and submit; see the status; after "needs a change" fix it and resend, with everything else kept. | V2-Q1, V2-Q2 |
| V2-DC-2 | **Farm fresh verification.** Optional part of the request, or added later by a verified seller; has its own status. | V2-DC-1, V2-Q3 |
| V2-DC-11 | **Submit verification in one request.** Seller details, documents and optional farm fresh are saved and sent together, or not at all. The payout account is saved separately first. | V2-DC-2, V2-SA-4 |
| V2-DC-3 | **Only verified sellers create deals.** Refused until approval, also for drafts made by the AI assistant; the app can read the seller's status. | V2-SA-1, V2-Q4 |
| V2-DC-4 | **Deal type.** Deal or Bulk deal, chosen at the start. | V2-Q5 |
| V2-DC-5 | **Pre-booking.** Option on a bulk deal, allowed only for a farm fresh verified seller. | V2-DC-4, V2-SA-1, V2-Q6, V2-Q7 |
| V2-DC-6 | **Who delivers.** Deal creator, stock at the Business, or Delivery Partner directly. Delivery options are validated against it; route is a request. Existing deals count as stock at the Business. | — |
| V2-DC-7 | **Seller history check.** Runs on submit, skipped for the seller's first deal; decides whether the history is negative. | V2-BU-1, V2-Q9 |
| V2-DC-8 | **Publish without Promoter and Business.** Deals delivered by the creator or directly by a Delivery Partner go live on submit when the history is not negative. Release together with V2-SA-2, which handles the negative ones. Removes the refusal V2-DC-6 added for submitting these deals, and lets the AI assistant ask who delivers. | V2-DC-6, V2-DC-7 |
| V2-DC-9 | **Deliver instant orders yourself.** The creator delivers and completes the order with the buyer OTP. | V2-BU-2, V2-Q12 |
| V2-DC-10 | **Group delivery.** The creator delivers all orders together, once the deal ends or the minimum joiners are reached. | V2-DC-9, V2-Q13 |
