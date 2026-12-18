# Delivery Partner: v2 tasks

Flow: [workflow.md](../workflow.md) · Status and build order: [progress.md](../progress.md) · Questions: [open-questions.md](../open-questions.md)

## Exists today

- Instant orders from a Business and route runs, offered to one ranked partner at a time.
- Pickup code for instant orders, buyer OTP on every delivery. Route pickup has no code (V2-BIZ-1).

## Tasks

| ID | Task | Needs |
|---|---|---|
| V2-DP-1 | **Direct deal requests.** When a deal with direct delivery ends, a nearby partner is asked to take all its orders. | V2-BU-2, V2-Q14 |
| V2-DP-2 | **Collect from the seller and deliver.** The partner collects with an OTP and delivers each order with the buyer OTP. | V2-DP-1 |
