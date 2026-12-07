# Promoter — tasks

Step 2. Flows: [workflow.md](workflow.md). Status: [progress.md](../progress.md).

## Exists today

- Invitations go to all eligible users in the village; first acceptance wins.
- Direct publish when the creator holds the accepting role; business owner review (block, republish request).
- Deal hold and release (flow 3D, commit `510aa3e`).
- Routes with a fixed courier and vehicle; Promoter accepts delivery requests and manages a Delivery Team.

## Tasks, in order

PR-1 to PR-5 are shared building blocks that later steps reuse.

| ID | Flow | Task | Needs |
|---|---|---|---|
| PR-1 | 3A | **Publication settings.** Maximum search distance, publication timeout, ranking weights; Super Admin edits, Native Admin views. | — |
| PR-2 | 3A | **Ranking service.** Weighted distance, rating and cancellations; separate weights per role; no ratings means a neutral score. | PR-1, IU-3, [Q11](../open-questions.md) |
| PR-3 | 3A | **One-at-a-time offers.** Offer to the top candidate; move on at once on reject or on timeout; stop when the list is exhausted. | PR-2 |
| PR-4 | 3A | **Timeout processing.** Expired offers advance without anyone calling an endpoint. | PR-3, [Q3](../open-questions.md) |
| PR-5 | 3A | **Escalations.** Record a failed search against a village and notify admins. Admin screens come in the Native Admin step. | PR-3 |
| PR-6 | 3A | **Saved location.** Required to receive publication requests. | — |
| PR-7 | 3A | **Nearest-Promoter publication requests.** Replace invite-all; exhausted search returns the deal to draft and notifies creator and Native Admin. | PR-4, PR-5, PR-6 |
| PR-8 | 3A | **Review, edit and publish.** Edit during review; publish globally. Changing delivery options on accept is already built (IU-2). | PR-7 |
| PR-9 | 3B | **Own business deals.** Publish directly with the business location as hub; keep owner review. | IU-1 |
| PR-10 | 3A | **Retire old deal settings** `deal_accepting_roles` and `deal_acceptance_timeout_hours`; pending invitations finish on the old timeout. | PR-7 |

## Parts of these flows built in later steps

| Part | Step |
|---|---|
| 3A: publish blocked until the Business accepts | [Business](../04-business/tasks.md) |
| 3C: route delivery | [Delivery Partner](../03-delivery-partner/tasks.md) |
