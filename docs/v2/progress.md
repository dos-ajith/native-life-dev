# v2 progress

Last updated: 2026-12-18

Status values: Not started, In progress, Blocked, Done. Task status is recorded only here.

**Done:** 14 of 23 tasks.

**Next:** V2-PR-2, Confirm route delivery. Blocked by V2-Q11 until it is answered.

## By role

| Role | Tasks | Done | State |
|---|---|---|---|
| [Deal creator](tasks/01-deal-creator.md) | 11 | 9 | In progress |
| [Super Admin](tasks/02-super-admin.md) | 4 | 3 | In progress |
| [Promoter](tasks/03-promoter.md) | 2 | 1 | In progress |
| [Business Partner](tasks/04-business.md) | 1 | 0 | Not started |
| [Buyer](tasks/05-buyer.md) | 3 | 1 | In progress |
| [Delivery Partner](tasks/06-delivery-partner.md) | 2 | 0 | Not started |

## Build order

Tasks are grouped by role but built in this order, because the roles depend on each other.

| # | Task | Title | Role | Status |
|---|---|---|---|---|
| 1 | V2-DC-1 | Verification request | Deal creator | Done |
| 2 | V2-DC-2 | Farm fresh verification | Deal creator | Done |
| 3 | V2-SA-1 | Seller verification review | Super Admin | Done |
| 4 | V2-DC-3 | Only verified sellers create deals | Deal creator | Done |
| 5 | V2-DC-4 | Deal type | Deal creator | Done |
| 6 | V2-SA-4 | Verification document lists | Super Admin | Done |
| 7 | V2-DC-5 | Pre-booking | Deal creator | Done |
| 8 | V2-DC-11 | Submit verification in one request | Deal creator | Done |
| 9 | V2-DC-6 | Who delivers | Deal creator | Done |
| 10 | V2-BU-1 | Seller rating | Buyer | Done |
| 11 | V2-DC-7 | Seller history check | Deal creator | Done |
| 12 | V2-DC-8 | Publish without Promoter and Business | Deal creator | Done |
| 13 | V2-SA-2 | Held deals | Super Admin | Done |
| 14 | V2-PR-1 | Automatic publishing | Promoter | Done |
| 15 | V2-PR-2 | Confirm route delivery | Promoter | Not started |
| 16 | V2-BU-2 | Options at checkout | Buyer | Not started |
| 17 | V2-DC-9 | Deliver instant orders yourself | Deal creator | Not started |
| 18 | V2-DC-10 | Group delivery | Deal creator | Not started |
| 19 | V2-DP-1 | Direct deal requests | Delivery Partner | Not started |
| 20 | V2-DP-2 | Collect from the seller and deliver | Delivery Partner | Not started |
| 21 | V2-BIZ-1 | Route handover with OTP | Business Partner | Not started |
| 22 | V2-SA-3 | Money for the new deliveries | Super Admin | Not started |
| 23 | V2-BU-3 | Rate after receiving | Buyer | Not started |

## Release notes

- Release V2-DC-4 to V2-SA-3 together: once a seller can choose who delivers, checkout, delivery and payouts must support it.
- Since V2-DC-8, deals delivered by the creator or directly by a Delivery Partner are published on submit. Since V2-SA-2, a seller with a negative history is held for a Super Admin, who publishes or rejects it with a reason.
- V2-DC-3 locks out unverified sellers, and sellers and businesses without a payout account; release it with the app's verification screens.

## Log

- 2026-12-17: v2 plan written from the updated Whimsical board, then split by role.
- 2026-12-17: V2-DC-1 done: `/me/seller-verification` endpoints, migration `b9e4c7a1f6d3` applied locally, tests and browser check passed.
- 2026-12-17: V2-DC-2 done: `/me/farm-verification` endpoints, migration `c5d8f2b7e3a9` applied locally, tests and browser check passed.
- 2026-12-17: V2-SA-1 done: `/admin/seller-verifications` and `/admin/farm-verifications`, permission `seller_verification.review`, migration `d2a7e9c4b6f1` applied locally, tests and browser check passed.
- 2026-12-17: V2-DC-3 done: create and submit need a verified seller with a payout account, also through the AI assistant; no migration, task tests and browser check passed.
- 2026-12-17: V2-DC-4 done: `deal_type` on deals and as an Explore filter, the AI assistant asks for it, migration `e8c3b5d9f2a7` applied locally, task tests and browser check passed.
- 2026-12-17: V2-SA-4 done: `/admin/verification-documents/{purpose}` for the seller and farm lists, `document_key` on uploads, migration `f4b8d1c6a3e9` applied locally, task tests and browser check passed.
- 2026-12-17: V2-DC-5 done: `pre_booking_enabled` on bulk deals for approved farms, buyers order before the start date, migration `a7d2e5f9c1b4` applied locally, task tests and browser check passed.
- 2026-12-17: V2-DC-11 done: `POST /me/seller-verification/submit-all` takes seller details, documents and optional farm fresh in one form; the fixed farm photo was dropped, so farm fresh needs its location and the admin's documents; no migration, task tests and browser check passed.
- 2026-12-17: V2-DC-6 done: `delivered_by` and `route_requested` on deals, delivery options checked against who delivers, new `group` option, submit refused for creator and direct deals until V2-DC-8, migration `b3f7c1e9d5a2` applied locally, task tests and browser check passed.
- 2026-12-17: V2-BU-1 done: new `seller` rating subject for the creator of an individual deal, business deals keep the Business rating, migration `c4e8a2f6d1b9` applied locally, task tests and browser check passed.
- 2026-12-17: V2-DC-7 done: every submit checks the seller's ratings of the last 90 days and records `first_deal`, `clear` or `negative` in the activity log; nothing is held until V2-DC-8 and V2-SA-2; no migration, task tests and browser check passed.
- 2026-12-18: V2-DC-8 done: creator and direct Delivery Partner deals publish on submit with no Promoter or Business; a negative history is refused until V2-SA-2; the AI assistant asks who delivers; no migration, task tests and browser check passed.
- 2026-12-18: V2-SA-2 done: low-rated creator and direct deals go to `held_for_review`; `/admin/deals/{deal_id}/review/publish` and `/review/reject` with permission `deal.review_held`; V2-Q10 answered; migration `d6b2f8a4c1e7` applied locally; task tests and browser check passed.
- 2026-12-18: V2-PR-1 done: a deal publishes itself once both the Promoter and the Business accepted, in either order; `/publish` kept for deals already in review; new notification `deal_auto_published`, migration `e1c5a9d3f7b2` applied locally; task tests and browser check passed.
