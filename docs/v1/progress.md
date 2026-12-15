# v1 progress

Last updated: 2026-12-15

Status values: Not started, In progress, Blocked, Done. Task status is recorded only here.

**Current step:** 6, Native Admin. **Done:** 46 of 53 tasks. Steps 1 to 4 are complete; step 5 has no tasks.

**Next:** NA-1, escalation queue.

## By role

| Step | Role | Tasks | Done | State |
|---|---|---|---|---|
| 1 | Individual User | 7 | 7 | Done |
| 2 | Promoter | 10 | 10 | Done |
| 3 | Delivery Partner | 19 | 19 | Done |
| 4 | Business / Service Provider | 10 | 10 | Done |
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
| PR-1 | Publication settings | Done |
| PR-2 | Ranking service | Done |
| PR-3 | One-at-a-time offers | Done |
| PR-4 | Timeout processing | Done |
| PR-5 | Escalations | Done |
| PR-6 | Saved location | Done |
| PR-7 | Nearest-Promoter publication requests | Done |
| PR-8 | Review, edit and publish | Done |
| PR-9 | Own business deals | Done |
| PR-10 | Retire old deal settings | Done |

## Step 3: [Delivery Partner](03-delivery-partner/tasks.md)

| Task | Title | Status |
|---|---|---|
| DP-1 | Role | Done |
| DP-2 | Own vehicle and documents | Done |
| DP-3 | Admin review | Done |
| DP-4 | Delivery settings | Done |
| DP-5 | Go online / offline | Done |
| DP-6 | Eligibility and ranking | Done |
| DP-7 | Instant offers | Done |
| DP-8 | Buyer choices when nobody is left | Done |
| DP-9 | Pickup code | Done |
| DP-10 | Failed instant delivery | Done |
| DP-11 | Route with start and end only | Done |
| DP-12 | Automatic stops | Done |
| DP-13 | Route run offers | Done |
| DP-14 | Run flow | Done |
| DP-15 | Distance in km | Done |
| DP-16 | Pay per km | Done |
| DP-17 | Dues and limits | Done |
| DP-18 | Remove the Delivery Team | Done |
| DP-19 | Offer again when a partner comes online | Done |

## Step 4: [Business / Service Provider](04-business/tasks.md)

| Task | Title | Status |
|---|---|---|
| BIZ-1 | Required location | Done |
| BIZ-2 | Existing businesses without a location | Done |
| BIZ-3 | Verification checks the location | Done |
| BIZ-4 | Participation settings | Done |
| BIZ-5 | Participation requests | Done |
| BIZ-6 | Participant hub | Done |
| BIZ-7 | Parallel submission | Done |
| BIZ-8 | Handover at the business | Done |
| BIZ-9 | Participation commission | Done |
| BIZ-10 | Ratings on the profile | Done |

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

## Release blockers

Not part of a role step or the 52 role tasks above.

| Task | Title | Status |
|---|---|---|
| REL-1 | Sign in with Apple | Not started |

REL-1: Apple requires it because the app offers Google sign-in. Follow how Google sign-in is built; the Apple credentials go in `.env` through `Settings`.

## Release notes

- The role slug `delivery-team` is now `delivery-partner` and the Swagger page moved to `/docs/delivery-partner`; each server needs the migration and `python -m scripts.seed`.
- Delivery Partner and route changes break the current mobile app and web admin endpoints; agree a cut-over with those teams.
- In step 3, delivery matching changes (DP-7 onward) before per-km pay (DP-16) exists; release step 3 as a whole.
- BIZ-2: after `alembic upgrade head`, run `python -m scripts.remind_business_locations` once on each server to notify owners of active businesses without a location; re-running it skips businesses already reminded.
- Before releasing step 3, a Super Admin must set `partner_rate_per_km` and `partner_cash_in_hand_limit`; both start at 0, and a 0 limit blocks new instant offers for any partner with unpaid cash.
- DP-7 needs migration `d7a2c9e5f1b3` on each server. Instant orders now go to Delivery Partners; older instant requests with a Promoter finish on the old flow, and the Promoter's `instant_fee` setting is no longer used.
- DP-8 needs migration `e3b8d1f6a2c4` on each server. Refunds are still handled outside the API; the buyer gets a notification with the amount due.
- DP-11 leaves existing route runs without a way to assign a courier or vehicle until DP-13 and DP-14; release step 3 as a whole.
- DP-10 needs migration `a8e4c2f7d1b6` on each server.
- Migration `b9f5d3a8e2c7` (partner pickup-confirmed notification type) is needed on each server after `a8e4c2f7d1b6`.
- Before releasing, REL-1 (Sign in with Apple) must be done.
- DP-9 needs migration `f6c1a8d3b5e7` on each server. Sellers can no longer mark an instant partner order shipped by hand; they enter the partner's pickup code.
- DP-12 needs `python -m scripts.seed` on each server: it deletes the `delivery_response_minutes` and `delivery_claim_minutes` settings. No migration; the unused `escalated_at`, `passed_over_promoter_id` and `held_notify_promoter_ids` columns on `delivery_requests` stay. Route requests still waiting when it is released expire on their old deadline and the buyer re-requests.
- DP-13 needs migration `d5e1b8c3a7f9` and `python -m scripts.seed` on each server (new setting `partner_run_offer_lead_minutes`, 60 minutes). The every-minute `scripts.process_offer_timeouts` job now also creates and offers each day's run, so the cron line is required. Promoter and courier route responses lose `vehicle`, `courier_id` and `courier` (they are on `run` now); the unused `courier_id` and `vehicle_id` columns on `delivery_routes` stay until DP-18.
- DP-16 needs migration `c6d2f8a1e4b7` on each server. Partner pay is created only while `partner_rate_per_km` is above 0; the Promoter's `courier_pay_per_delivery` no longer applies to new deliveries.
- DP-17 has no migration. Instant COD cash a partner collects becomes their dues (counted against `partner_cash_in_hand_limit` until paid online or netted in a paid payout), and the seller of such an order is paid by payout instead of owing COD dues. `/me/courier/cash/in-hand` now lists route cash only.
- DP-18 needs migration `e8b4c1d7f2a6` and `python -m scripts.seed` on each server. It drops `users.promoter_id`, `users.courier_pay_per_delivery`, `delivery_routes.courier_id` and `delivery_routes.vehicle_id` and deletes the `delivery_team.*` permissions; the `/delivery-team` endpoints are gone, so the mobile and admin team screens must go with this release.
- DP-19 needs migrations `a4d8e2c6f1b9` (admin cash received, outside the role steps) and `b7e3a9d5c2f4` (notification type `delivery_waiting_for_partner`) on each server. An unanswered offer still moves on only when the every-minute `scripts.process_offer_timeouts` job runs.
- NL-76 needs migration `9efa46940f5f` on each server. It adds the role document lists, with the starting set for Promoter, Club / Community, Business and Delivery Partner, and `document_key` on uploaded role documents. A Super Admin can edit the lists under Users & Access → Account Role Documents.
- BIZ-4 needs `python -m scripts.seed` on each server (new permission `participation_settings.view` and two setting rows). No migration. `participation_commission_percent` starts at 0; a Super Admin sets it before BIZ-9 is released.
- BIZ-5 needs migration `e4c8a1d7b3f6` and `python -m scripts.seed` (new setting `business_ranking_weights`) on each server. No participation request is sent until BIZ-7 starts the search.
- BIZ-6 needs migration `f7b2d9c4a6e1` on each server. No seed change.
- BIZ-7 needs migration `a3e9c5b1d8f2` on each server. From this release a deal without a business cannot go live unless an active, verified, located Product business is within `publication_max_distance_km`. Deals already with a Promoter when it is released can still be published without one.
- BIZ-8 needs migration `c4f8a2e6d9b1` on each server. No seed change. Sellers can no longer mark self pickup orders delivered by hand, so the app's collection OTP screens must go out with this release.
- BIZ-9 needs migration `e5a9c3d7f2b8` on each server. No seed change. `participation_commission_percent` starts at 0, so a Super Admin must set it for businesses to earn. Open orders are linked to their hosting business by the migration and keep a 0 commission.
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
| 2026-12-07 | PR-1 done: three publication settings, edited in the Settings editor; read-only `GET /admin/publication-settings` for Super Admin and Native Admin; tested and run through the flow tester. No migration; run `python -m scripts.seed` for the new permission and setting rows. |
| 2026-12-07 | PR-2 done: Q11 answered for Promoters; ranking by distance, rating and answered share using the PR-1 weights, tested. No endpoints, so no flow tester change; no migration. PR-3 must supply each Promoter's requests received and missed over the last 90 days. |
| 2026-12-07 | PR-3 coded and tested: `offers` table and offer service (one pending offer, move on when rejected or expired, 90-day miss history). No endpoints, so no flow tester change; migration `f2b6d4a8c1e3` not yet applied. |
| 2026-12-07 | Migration `f2b6d4a8c1e3` applied to the local database; PR-3 done. |
| 2026-12-07 | PR-4 done: Q3 answered (cron); `scripts/process_offer_timeouts.py` expires overdue offers and moves on, tested. No endpoints or migration; each server needs the cron line in the README. PR-7 must register the Promoter offer source. |
| 2026-12-07 | PR-5 done: Q17 answered; `escalations` table and service that tells the village's Native Admin, else Super Admins; tested; migration `a3d7f9c2e6b4` applied to the local database. No endpoints, so no flow tester change. PR-7 must call `EscalationService.raise_for_deal_publication` when a search is exhausted. |
| 2026-12-08 | PR-6 coded and tested: Q18 answered; `promoter_locations` table and `GET`/`PUT /me/promoter-location` for verified Promoters; added to the flow tester and run in a browser. Migration `b6e2d8f4a1c7` not yet applied. `nativelife_dev` is still at `e9a3c7f1b5d2`, so `f2b6d4a8c1e3` and `a3d7f9c2e6b4`, logged above as applied, are pending there too. |
| 2026-12-08 | Migrations `f2b6d4a8c1e3`, `a3d7f9c2e6b4` and `b6e2d8f4a1c7` applied to the local database and checked against `schema.dbml`; `python -m scripts.seed` added `publication_settings.view` and the three publication settings. |
| 2026-12-08 | PR-6 done: full test run has no new failures (1575 passed; the 49 failed and 77 errors are stale tests and Windows symlink tests, none touching PR-6). PR-7 must skip Promoters without a saved location. |
| 2026-12-08 | PR-7 coded and tested: Q19 answered (distance only). Submit offers the deal to the nearest ranked Promoter, one at a time. Decline or timeout moves on; nobody left returns it to draft (`deal_returned_to_draft`) and escalates. `/me/deal-invitations` shows the offer with `expires_at`. Run through the flow tester. Migration `c8f3a5e1d7b9` (notification type) not yet applied. Older invite-all deals finish on the old flow; PR-10 removes it and `acceptance_timeout()`. |
| 2026-12-08 | Migration `c8f3a5e1d7b9` applied to the local database; `deal_returned_to_draft` is in `notification_type`. |
| 2026-12-08 | PR-7 done: full test run has the same 49 failed and 77 errors as before PR-7, and 8 more passes (the new tests). |
| 2026-12-08 | PR-8 coded: Q20 to Q22 answered; accepting an offer holds the deal `in_review`, the Promoter switches route delivery and publishes (`PUT /deals/{id}/route-delivery`, `POST /deals/{id}/publish`). New tests pass and the flow was run through the flow tester; migration `d4a9f6b2e8c1` applied to the local database. Left before Done: compare the full test run with PR-7. Not covered: no admin way to release a deal stuck in review. |
| 2026-12-08 | PR-8 done: full test run has the same 49 failed and 77 errors as PR-7, and 5 more passes (the new tests). |
| 2026-12-08 | PR-9 done: Q23 and Q24 answered; a Promoter's deal for someone else's business is always pinned to the business location (create, edit, submit); direct publish and owner review unchanged. Tested and run through the flow tester; full test run has the same 49 failed and 77 errors as PR-8, and 4 more passes. No migration or new endpoints. |
| 2026-12-08 | PR-10 coded: the two old deal settings and `POST /deals/{id}/invitations/refresh` are removed; only a verified Promoter accepts; older invitations finish on their stored deadline. Deal tests and the flow tester pass. No migration; `python -m scripts.seed` deletes the two setting rows. Left before Done: compare the full test run with PR-9. |
| 2026-12-08 | PR-10 done: full test run (four parallel shards) has the same 49 failed and 77 errors as PR-9, with the same names, and no test data reached the database. Step 2 complete. |
| 2026-12-08 | DP-1 done: Q1 answered (rename); `delivery-team` is now `delivery-partner`, requestable and approved by a Super Admin; courier endpoints need the approved role. Tested and run through the flow tester; migration `e1c5b7a9d3f6` applied and `python -m scripts.seed` run. No new test failures with unit and integration run separately; `tests/integration/deals` and `test_deal_settings_parsing.py` on this machine are stale and could not run. |
| 2026-12-08 | DP-2 done: Q25 and Q26 answered; each vehicle has a registration number, documents and a verification status, with upload, download and submit endpoints. Tested and run through the flow tester; migration `f4b8d2a6c9e1` applied to the local database. No new test failures. DP-3 adds approve and reject; DP-5 must pick which verified vehicle is in use. |
| 2026-12-08 | DP-3 done: Q27 answered; a Native Admin reviews Delivery Partner requests and vehicles for users whose primary native place is their village (`/admin/delivery-vehicles`: list, detail, document, approve, reject), Super Admin all; vehicle review sends notifications. Tested and run through the flow tester; migration `a9c3e7f1b4d8` applied and `python -m scripts.seed` run (each server needs both). Full test run has the same failing names as before DP-3 and 8 more passes; the database changed only by the migration and seed. |
| 2026-12-08 | DP-4 done: Q28 answered; six `partner_*` settings (radius, offer timeout, auto-offline, rate per km, cash limit, ranking weights) edited in the Settings editor, read-only `GET /admin/delivery-partner-settings` for Super Admin and Native Admin. Tested and run through the flow tester. No migration; `python -m scripts.seed` run (each server needs it). Full test run has the same failing names as before DP-4 and 10 more passes; the database changed only by the seed. |
| 2026-12-08 | DP-5 done: Q29 and Q30 answered; `GET`, `PUT`, `DELETE /me/courier/availability` and `PUT /me/courier/availability/location`; a silent partner is offline after the auto-offline time and the every-minute job records it and notifies them. Location points are not activity-logged, as with route runs. Tested and run through the flow tester; migration `b2f6d9a4c7e1` applied to the local database (each server needs it; no seed). Full test run has the same failing names as before DP-5 and 7 more passes. |
| 2026-12-08 | DP-6 done: Q31 to Q33 answered; internal eligibility (online, verified, free, within radius; instant cash limit; route village as a native place) and ranking by distance, rating and cancellations, tested. No endpoints, so no flow tester change; no migration. Full test run has the same failing names as before DP-6 and 5 more passes. DP-7 must supply the pickup point and each partner's accepted and cancelled jobs over 90 days, add its offer kind and exclude partners with a pending delivery offer (Q33, DP-13 too), set `courier_id` on the accepted instant request, and settle Q34. A partner counts as busy with an instant order only while its request is `accepted`; DP-9 and DP-10 must extend that if pickup or return adds another state. DP-17 must switch the cash check from not handed over to dues unpaid. |
| 2026-12-09 | DP-7 done: Q10 and Q34 to Q38 answered; instant orders (deal and shop) are quoted per km and offered to one Delivery Partner at a time once the seller confirms, with accept, reject and cancel (`/me/courier/offers`, `GET /delivery/instant-quote`). Tested and run through the flow tester; migration `d7a2c9e5f1b3` applied to the local database and checked against `schema.dbml`. Unit and integration runs have the same failing names as without DP-7 (stale deal tests excluded, as for DP-1). DP-8 starts from the `expired` request; DP-16 sets partner pay, so no one is credited the instant fee now. |
| 2026-12-09 | DP-8 done: Q39 answered; when the latest delivery request is rejected or expired the buyer can switch the order to self pickup (`POST /me/orders/{order_id}/delivery/self-pickup`: fee removed from the total, paid fee refunded) or cancel a confirmed order (full refund notice if paid online); re-request already existed. Tested and run through the flow tester; migration `e3b8d1f6a2c4` (three notification types) applied to the local database and checked against `schema.dbml`. Unit and integration runs have the same failing names as before DP-8, and 12 more passes. |
| 2026-12-09 | DP-9 done: Q40 answered (reuse shipped); the partner's courier request shows a 6-digit `pickup_code`, the seller or business confirms it (`POST …/pickup`), the order becomes shipped and the buyer is told; the partner can start only after that and cannot cancel after it; `POST /me/courier/requests/{id}/pickup-code/renew` after five wrong codes. Tested and run through the flow tester; migration `f6c1a8d3b5e7` applied to the local database and checked against `schema.dbml`. Unit and integration runs have the same failing names as before DP-9, and 14 more passes. DP-10 must treat a returned parcel as going back to the pickup point after pickup. |
| 2026-12-09 | DP-10 done: Q41 and Q42 answered; on an accepted, picked-up instant delivery the first failed attempt is final (photo required, order cancelled, buyer told), the partner stays busy until `POST /me/courier/requests/{id}/return`, which notifies the seller. Tested and run through the flow tester; migration `a8e4c2f7d1b6` applied to the local database and checked against `schema.dbml`. Unit and integration runs have the same failing names as before DP-10, and 3 more passes. DP-16 must pay a returned failed instant trip (pickup to drop km); DP-17 must count dues for a failed COD instant order as none, since no cash was collected. |
| 2026-12-09 | DP-9 follow-up after mobile review: the partner is notified when the seller confirms the pickup (`delivery_pickup_confirmed`, migration `b9f5d3a8e2c7` applied locally); the seller's orders show `pickup_awaiting`, `pickup_locked`, `pickup_attempts_left`; notifications carry `order_id`. Tested and checked in the flow tester; unit and integration runs have the same failing names, and 2 more passes. |
| 2026-12-09 | DP-11 done: Q4 answered; a route is created and edited with a name, start and end only. `coverage_radius_m` is optional with a 5000 m default and `path` stays optional; `courier_id` and `vehicle_id` are gone from create and update, and the route-assigned alerts are no longer sent. Tested and run through the flow tester; no migration. Unit and integration runs have the same failing names as before DP-11, and 3 more passes. The `courier_id` and `vehicle_id` columns and `notify_route_courier_change` stay for DP-13 and DP-14 to replace. |
| 2026-12-09 | DP-12 done: Q5 answered (keep start-to-end order); a route order's delivery request is created already accepted for the route owner and joins the next run, also after online payment; Promoter accept and reject endpoints, escalation to other Promoters and the two delivery timeout settings are removed; the Promoter list is read-only. Tested and run through the flow tester; no migration. Unit and integration runs have the same 63 failing names as before DP-12 (stale deal tests excluded, as for DP-1). DP-13 must assign the Delivery Partner to the run; until then an accepted route request has no `courier_id`. |
| 2026-12-09 | Role management module (outside the role steps; overlaps NA-3 and SA-3): Q43 to Q46 answered; admins list, search and filter users and upgrade or downgrade a role directly (`/admin/role-management/users`), the user is notified (`role_upgraded`, `role_downgraded`), and four `role_management.*` permissions let any role run it. Tested and run through the flow tester; migration `c1d7e3a9f5b2` (two notification types) applied to the local database and checked against `schema.dbml`. The Super Admin partner downgrade does not pay out; the final payout waits for DP-17. |
| 2026-12-09 | DP-13 done: Q6 answered; the every-minute job creates the day's run `partner_run_offer_lead_minutes` before the Promoter's route start time (working days, route has accepted stops) and offers it to one ranked partner at a time (`route_run` offers, a pending run offer counts as busy). `GET /me/courier/run-offers`, accept and reject assign the run, with the vehicle the partner is online with; courier routes, stops, tracking, start and finish now read the run, not `route.courier_id`; the Promoter sees `run` with the partner and can retry with `POST /me/delivery-routes/{id}/run/retry` when nobody accepted; an unstarted run from an earlier day expires. Tested and run through the flow tester in a browser; migration `d5e1b8c3a7f9` applied to the local database and checked against `schema.dbml`, seed run. Unit and integration runs have the same failing names as before DP-13 (stale deal tests excluded, as for DP-1), and 9 more passes. DP-14 must settle Q2; start and finish already work from the assigned run. DP-15 and DP-16 can read the route length from the run's route; nobody is paid per run yet. |
| 2026-12-10 | DP-14 done: Q2 answered (enforce, with an admin override). A partner cannot finish a run while COD cash collected on it (route, run date, delivered by them) is not received by the route's Promoter through the existing `POST /me/delivery-cash/handovers`. A Native Admin of the partner's village or a Super Admin (`delivery_partner.review`) lists such runs with `GET /admin/delivery-route-runs/awaiting-cash` and finishes one with `POST /admin/delivery-route-runs/{run_id}/finish` and a reason; the cash stays owed, the partner and Promoter get `delivery_run_finished_by_admin`, and the run shows `finish_override_reason`. Start already uses the run's vehicle since DP-13. Also fixed: a successful finish returned 404 because the response re-read the route through the open-run check. Migration `f3b9d2e7a4c1` applied to the local database and checked against `schema.dbml`. Tested and run through the flow tester in a browser; the full run has no new failing names (the 20 new names since PR-10 fail the same way at HEAD). `delivery_routes.courier_id` and `vehicle_id` are now unused and left for DP-18 to drop. |
| 2026-12-10 | DP-15 done: an instant delivery request stores `distance_km` (pickup to drop) from the checkout quote that set the fee, and a re-request copies it; a route run stores the route length (start to end, or the path) when it starts. `distance_km` is on run offers (live route length), the run object and the partner's request list and detail; instant offers now show the stored figure. Migration `a4c8e1f6b2d9` applied to the local database and checked against `schema.dbml`. Tested and run through the flow tester in a browser; the full run has the same failing names as after DP-14. Requests and runs from before DP-15 have `distance_km` null and are not backfilled; DP-16 must handle that when paying per km. |
| 2026-12-10 | DP-16 done: Q47 and Q48 answered (the platform pays; instant earns the fee charged at checkout, a run earns route km × the rate at finish). A delivered instant job, or a failed one once the parcel is returned, adds a `courier` earning of the order's delivery fee (source `delivery_request`); a finished run, also one an admin finished, adds `distance_km` × `partner_rate_per_km` (source `route_run`; the route length now if `distance_km` is null). Earnings are available at once and are skipped at 0. New deliveries no longer set `courier_fee_amount`, so the Promoter keeps the whole route fee. `/me/earnings` items gain `delivery_request_id` and `route_run_id`; a deleted route keeps the run earning (`route_run_id` set null). Migration `c6d2f8a1e4b7` applied to the local database and checked against `schema.dbml`. 8 new tests pass; run through the flow tester in a browser; the full run has no new failing names (the 3 business migration tests that changed from error to failure fail on `verification_status`, unrelated). DP-17 adds instant COD dues to these rows. |
| 2026-12-10 | DP-17 done: Q49 to Q51 answered (the partner owes all instant COD cash and the platform pays the seller; cash clears the limit once settled; a partner with dues may be downgraded). An instant COD job's `courier` earning carries `dues_amount` = cash collected (owed), even at a 0 fee; the seller row of a partner-collected cash order is `online` with no dues. Eligibility counts owed courier dues against the cash limit. `/me/dues` includes partner dues with new `earnings_offset` and `amount_to_pay`; `/me/dues/pay` links the balance net of available earnings and settles both when paid. New `GET /me/courier/statement`. No migration. 11 new tests pass; run through the flow tester in a browser; the full run's 62 failures all fail on HEAD too, and its errors are stale local tests (removed `delivery_timeout_service`, `RoleName.DELIVERY_TEAM`). |
| 2026-12-10 | DP-18 done: Q52 answered (drop the team columns, keep `courier_fee_amount`). Removed the `/delivery-team` endpoints, the team service, scope and vehicle helpers, the team dev seed script, the three `delivery_team.*` permissions, and the Team Swagger group and Postman folder; `/me/courier/profile` loses `promoter` and `courier_pay_per_delivery`, buyer route options lose `vehicle_type` and `vehicle_name`. Migration `e8b4c1d7f2a6` applied to the local database and checked against `schema.dbml`. 6 new tests pass; run through the flow tester in a browser (Promoter cash handover, partner profile). The full run has the same 62 failing names as DP-17 and 8 fewer errors. Step 3 is complete. |
| 2026-12-10 | BIZ-1 done: creating a business already required a location inside a supported village, so the only change is that `POST /businesses/{business_id}/resubmit` returns 422 for a business without one. No migration. 2 new tests pass; run through the flow tester in a browser; unit and integration runs have the same 66 failing names with and without the change. BIZ-2 covers verified and pending businesses without a location. |
| 2026-12-10 | NL-76 (outside the role steps): each verified role has an admin-managed list of verification documents (`/admin/account-roles/{role_id}/documents`, new permission `account_role_document.manage`). `GET /account-roles` and `GET /upgrade-requests/roles` return them (English `label` and `hint`; the app translates), and registration, role upgrade and re-upload take `documents[<key>]` files checked for required, format, size and count; after a rejection only the replaced documents are sent. The old single `document` field still works. 13 new tests pass and the flow was run through the flow tester in a browser; unit and integration runs have the same 66 failing names with and without the change. Migration `9efa46940f5f` applied to the local database and checked against `schema.dbml`; `python -m scripts.seed` added `account_role_document.manage` for Super Admin. |
| 2026-12-11 | BIZ-2 done: Q53 and Q54 answered (refuse submit for a business without a location, replacing Q23's sent-coordinates fallback; notify owners once plus an app banner). `POST /deals/{deal_id}/submit` returns 422 for a deal whose business has no location, checked before the product checks; drafts are unaffected. New `business_location_required` notification (migration `d4a7c2e9b1f3` adds the enum value) sent by `scripts/remind_business_locations.py`, which skips businesses with a `BUSINESS_LOCATION_REMINDED` activity log entry. 4 new tests pass; run through the flow tester in a browser. The full run's 63 failures are unrelated: 56 fail on HEAD too, and 7 PostGIS tests fail on stale code (native place `slot`, product `price`, post audience, missing `verification_status`). |
| 2026-12-11 | BIZ-3 done: `POST /admin/businesses/{business_id}/approve` returns 422 for a business without a map location (Native and Super Admins, escalated included); reject and escalate still work, so the owner pins it and resubmits as in BIZ-1. Pinned locations always sit in a supported village, so no separate village check. No migration, endpoint shape or permission change. The flow tester's admin Businesses list shows the pin and village or "no location", with an Open map action. 2 new tests pass; the committed plugin approval test now pins its business. Run through the flow tester in a browser. The full run's 63 failures all fail on HEAD too; 113 errors as in BIZ-2. |
| 2026-12-14 | DP-19 done: Q55 answered (same day only; buyer told the order is waiting; escalation stays open). An instant search with nobody left now tells the buyer `delivery_waiting_for_partner` instead of `delivery_expired`, and going online (`PUT /me/courier/availability`) restarts the search, as a system re-request, for each order whose instant search expired today and is still confirmed and instant, when the partner is free, in range, under the cash limit, not the buyer or seller and was not offered that request. No new endpoints. Tested (7 integration tests) and run through the flow tester, which now refreshes offers after going online; migration `b7e3a9d5c2f4` (with the admin cash migration `a4d8e2c6f1b9`) applied to the local database and checked against `schema.dbml`. Full run: 58 failed and 111 errors, all in files this change does not touch or stale against earlier tasks, after fixing the one it caused (`test_delivery_distance_km` called the renamed `search_again`). Run with `PUSH_PROVIDER=disabled` because the local `.env` points FCM at a Render-only file. A partner who becomes free while already online is not offered waiting orders. |
| 2026-12-15 | BIZ-4 done: two settings, `participation_timeout_minutes` (1 to 1440, starts at 30) and `participation_commission_percent` (0 to 100 with at most two decimals, starts at 0), edited in the Settings editor; read-only `GET /admin/participation-settings` for Super Admin and Native Admin (`participation_settings.view`). Nothing reads them yet (BIZ-5 and BIZ-9); business ranking weights and search distance are left to BIZ-5. Also fixed: a very large percent such as `1e40` in any percent setting returned 500, now 422. No migration. 31 new tests pass; run through the flow tester in a browser. The full run has the same 167 failing or erroring names with and without the change. |
| 2026-12-15 | BIZ-5 done: Q56 answered (any Product business). `DealParticipationSearch` offers a deal to one active, verified, located Product business at a time, never the seller's own, within `publication_max_distance_km`; ranked by distance, rating and answered share with the new `business_ranking_weights` (50/30/20, shown in `GET /admin/participation-settings`). An owner is asked once per search, for their best-ranked business (`offers.business_id`). Owners use `/me/participation-requests` (list, accept, decline); the every-minute job moves unanswered requests on; nobody left returns the deal to draft, tells the seller and escalates. Migration `e4c8a1d7b3f6` applied to the local database and checked against `schema.dbml`. Run through the flow tester in a browser. Only this task's and related tests were run, at the user's request; no full run. BIZ-6 must handle the accepted offer (hub, access to the deal, telling the seller). BIZ-7 must call `DealParticipationSearch.start` on submit and cancel the other search when one fails, including when the deal is already `in_review`, which returning to draft does not cover. |
| 2026-12-15 | BIZ-6 done: Q57 answered (the business confirms the stock; nothing is blocked). Accepting stores `deals.participating_business_id` and tells the seller; deal and self pickup order responses, Delivery Partner pickup and Promoter distance then use the business's address and pin. The seller's own pickup is kept and applies again when the deal returns to draft or is unpublished, which also clears the participant. Owners use `GET /me/participating-deals` and `POST /me/participating-deals/{deal_id}/stock-received`. A participating owner is never offered the delivery as a partner. Migration `f7b2d9c4a6e1` applied to the local database and checked against `schema.dbml`. 11 new tests pass; run through the flow tester in a browser. Related deal, order, delivery and cart tests: 39 fail or error, the same names as without the change; no full run, at the user's request. Left for BIZ-8: the participating owner cannot see the orders or enter the pickup code yet. Undecided: a published deal stays live if its participating business is deactivated. |
| 2026-12-15 | BIZ-7 done: Q58 answered (a Promoter's own deal is published as soon as a business accepts). Submitting a deal without a business starts the participation and Promoter searches together; nobody is asked when either side has no candidate. Publishing gives 409 until a business accepts, then the Promoter gets `deal_ready_to_publish`. When either search ends with nobody (`DealDraftReturn`), the deal returns to draft from pending or review, the other request is withdrawn and anyone who had accepted gets `deal_acceptance_cancelled`. An ended deal can no longer be accepted by a business, and a Promoter whose own deal is waiting cannot be downgraded. Migration `a3e9c5b1d8f2` applied to the local database. 15 new tests pass and the older publication, review and self-publish tests were adapted; run through the flow tester in a browser. Only this task's and related tests were run, at the user's request; no full run. |
| 2026-12-15 | BIZ-8 done: Q59 to Q62 answered. Every self pickup order is completed with a 6-digit collection OTP held by the buyer or representative (5 tries, renewable). The owner of a participating business lists the deal's orders under `/me/participating-deals/{deal_id}/orders` and enters the pickup code and the collection OTP; confirming and cancelling stay with the seller. A failed instant order stays open: once returned, it is collected with the OTP, or cancelled by the buyer or seller with the delivery fee kept; the seller's COD dues then include that fee. Migration `c4f8a2e6d9b1` applied to the local database and checked against `schema.dbml`. 11 new tests pass; related tests show no new failures; the full suite was not run. Run through the flow tester in a browser. |
| 2026-12-15 | BIZ-9 done: Q63 and Q64 answered. A business that hosts a deal earns `participation_commission_percent` of the items total on each order, fixed at checkout and taken from the seller (new beneficiary `participating_business`, paid with the business's own payouts). When the hosting business enters the collection OTP of a cash order it owes the full cash, less its commission, and the seller is paid through payouts. Also fixed, for Delivery Partners too: a payout that netted dues left the earning on the same entry unsettled, and left it out when it became available after the cut-off. Migration `e5a9c3d7f2b8` applied to the local database and checked against `schema.dbml`. 11 new tests pass; run through the flow tester in a browser. Related tests: 12 remaining failures and 6 files that cannot be imported come from old tests, none from this change; the full suite was not run. |
| 2026-12-15 | BIZ-10 done: `GET /explore/businesses/{business_id}` and `GET /businesses/{business_id}` return `rating` (`average`, `count`) from valid order and booking ratings. Participation ranking already used the average since BIZ-5; a test now covers it. Review text is not shown and a hosting business cannot be rated on the deals it hosts (Q65 and Q66, open, not blocking). No migration. 4 new tests pass; run through the flow tester in a browser. Related tests: 73 passed; 2 failures and 3 files that cannot be imported come from old tests that use removed code; the full suite was not run. |
