# v1 progress

Last updated: 2026-12-07

Status values: Not started, In progress, Blocked, Done. Task status is recorded only here.

**Current step:** 2, Promoter. **Done:** 7 of 52 tasks. Step 1 is complete.

**Next:** PR-1, publication settings.

## By role

| Step | Role | Tasks | Done | State |
|---|---|---|---|---|
| 1 | Individual User | 7 | 7 | Done |
| 2 | Promoter | 10 | 0 | Not started |
| 3 | Delivery Partner | 18 | 0 | Not started |
| 4 | Business / Service Provider | 10 | 0 | Not started |
| 5 | Club / Community | 0 | — | No changes |
| 6 | Native Admin | 3 | 0 | Not started |
| 7 | Super Admin | 4 | 0 | Not started |

## Step 1: [Individual User](01-individual-user/tasks.md)

| Task | Title | Status |
|---|---|---|
| IU-1 | Pinned deal hub | Done |
| IU-2 | Deal delivery options | Done |
| IU-3 | Rating model | Done |
| IU-4 | Rate and review | Done |
| IU-5 | Booking rating | Done |
| IU-6 | Representative order | Done |
| IU-7 | Post visibility | Done |

## Step 2: [Promoter](02-promoter/tasks.md)

| Task | Title | Status |
|---|---|---|
| PR-1 | Publication settings | Not started |
| PR-2 | Ranking service | Not started |
| PR-3 | One-at-a-time offers | Not started |
| PR-4 | Timeout processing | Not started |
| PR-5 | Escalations | Not started |
| PR-6 | Saved location | Not started |
| PR-7 | Nearest-Promoter publication requests | Not started |
| PR-8 | Review, edit and publish | Not started |
| PR-9 | Own business deals | Not started |
| PR-10 | Retire old deal settings | Not started |

## Step 3: [Delivery Partner](03-delivery-partner/tasks.md)

| Task | Title | Status |
|---|---|---|
| DP-1 | Role | Not started |
| DP-2 | Own vehicle and documents | Not started |
| DP-3 | Admin review | Not started |
| DP-4 | Delivery settings | Not started |
| DP-5 | Go online / offline | Not started |
| DP-6 | Eligibility and ranking | Not started |
| DP-7 | Instant offers | Not started |
| DP-8 | Buyer choices when nobody is left | Not started |
| DP-9 | Pickup code | Not started |
| DP-10 | Failed instant delivery | Not started |
| DP-11 | Route with start and end only | Not started |
| DP-12 | Automatic stops | Not started |
| DP-13 | Route run offers | Not started |
| DP-14 | Run flow | Not started |
| DP-15 | Distance in km | Not started |
| DP-16 | Pay per km | Not started |
| DP-17 | Dues and limits | Not started |
| DP-18 | Remove the Delivery Team | Not started |

## Step 4: [Business / Service Provider](04-business/tasks.md)

| Task | Title | Status |
|---|---|---|
| BIZ-1 | Required location | Not started |
| BIZ-2 | Existing businesses without a location | Not started |
| BIZ-3 | Verification checks the location | Not started |
| BIZ-4 | Participation settings | Not started |
| BIZ-5 | Participation requests | Not started |
| BIZ-6 | Participant hub | Not started |
| BIZ-7 | Parallel submission | Not started |
| BIZ-8 | Handover at the business | Not started |
| BIZ-9 | Participation commission | Not started |
| BIZ-10 | Ratings on the profile | Not started |

## Step 6: [Native Admin](06-native-admin/tasks.md)

| Task | Title | Status |
|---|---|---|
| NA-1 | Escalation queue | Not started |
| NA-2 | Reported reviews | Not started |
| NA-3 | Delivery Partner management | Not started |

## Step 7: [Super Admin](07-super-admin/tasks.md)

| Task | Title | Status |
|---|---|---|
| SA-1 | Escalations across all villages | Not started |
| SA-2 | Dashboard statistics | Not started |
| SA-3 | Delivery Partner role removal | Not started |
| SA-4 | Delivery Partner payouts and statements | Not started |

## Release notes

- Delivery Partner and route changes break the current mobile app and web admin endpoints; agree a cut-over with those teams.
- In step 3, delivery matching changes (DP-7 onward) before per-km pay (DP-16) exists; release step 3 as a whole.
- The "Proposed Changes v2" Whimsical file lacks the later route changes; v1 is the current reference.

## Log

| Date | Update |
|---|---|
| 2026-12-04 | v1 flow charts finished; documents organised by role. |
| 2026-12-04 | IU-7 coded and tested; migration `b4d8f1a6c2e9` not yet applied. |
| 2026-12-04 | Migration `b4d8f1a6c2e9` applied to the local database; IU-7 done. |
| 2026-12-04 | IU-7 added to the flow tester and the flow tested in a browser. |
| 2026-12-04 | IU-1 coded, tested and run through the flow tester; migration `d2f7a9c4e1b8` not yet applied. |
| 2026-12-04 | Migration `d2f7a9c4e1b8` applied to the local database; IU-1 done. |
| 2026-12-04 | IU-2 done: individual sellers offer self pickup only; self pickup orders carry the pickup coordinates. No migration. |
| 2026-12-04 | IU-2 changed: self-pickup-only rule removed; the Promoter can change delivery options when accepting. Tested and run through the flow tester. |
| 2026-12-04 | IU-3 done: rating table and rules (Q13, Q14), tested; migration `a7e3c9d1f5b2` applied to the local database. No endpoints, so no flow tester change. |
| 2026-12-07 | IU-4 done: `GET` and `POST /me/orders/{order_id}/ratings` for the buyer, tested and run through the flow tester. No migration. |
| 2026-12-07 | IU-5 done: Q9 answered (one ratings table); `GET` and `POST /me/bookings/{booking_id}/ratings`, tested and run through the flow tester; migration `c4e8b2f6a9d3` applied to the local database. |
| 2026-12-07 | IU-6 done: Q15 and Q16 answered; optional `representative_id` at checkout, OTP and tracking go to the representative, `GET /me/represented-orders` (list, detail, delivery); tested and run through the flow tester; migration `e9a3c7f1b5d2` applied to the local database. Step 1 complete. |
