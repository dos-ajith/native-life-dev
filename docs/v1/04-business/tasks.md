# Business / Service Provider — tasks

Step 4. Flows: [workflow.md](workflow.md). Status: [progress.md](../progress.md).

## Exists today

- Business creation, documents, images, verification, resubmission, escalation to Super Admin, plugins.
- `Business.location` is optional.
- Business orders, bookings and refunds (flow 5E).

## Tasks, in order

| ID | Flow | Task | Needs |
|---|---|---|---|
| BIZ-1 | 5A | **Required location** before submitting for verification. | — |
| BIZ-2 | 5A | **Existing businesses without a location:** prompt owners; no deal or participation requests until set. | BIZ-1 |
| BIZ-3 | 5A | **Verification checks the location** (admin side). | BIZ-1 |
| BIZ-4 | 5C | **Participation settings:** timeout and commission. | PR-1 |
| BIZ-5 | 5C | **Participation requests.** Nearest in category, ranked, one at a time; exhausted search returns the deal to draft. | BIZ-1, BIZ-4, PR-4, PR-5 |
| BIZ-6 | 5C | **Participant hub.** Accepting moves the hub, records the stock drop-off and makes the business the pickup point. | BIZ-5 |
| BIZ-7 | 2B, 3A | **Parallel submission.** Participation and Promoter requests together; publish blocked until the business accepts; failure of either cancels the other. Applies to every deal without a business, including a Promoter's own, which still needs no Promoter request ([Q24](../open-questions.md)). | BIZ-6, PR-8 |
| BIZ-8 | 5D | **Handover at the business:** self pickup OTP for buyer or representative; returned items collected or cancelled. | IU-6, DP-10 |
| BIZ-9 | 5D | **Participation commission** as a new earnings beneficiary. | BIZ-4, BIZ-6 |
| BIZ-10 | 5D | **Ratings on the profile,** used in participation ranking. | IU-4, BIZ-5 |
