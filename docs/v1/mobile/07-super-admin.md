# Mobile prompt: Super Admin

Give this file to the mobile developer or their coding assistant: "Update the app for the task section below. Use only the endpoints, fields and errors listed; ask the backend team if something is missing."

## SA-1: Escalations across all villages

Admin panel only: nothing changes for the mobile app.

## SA-2: Dashboard statistics

Admin panel only: nothing changes for the mobile app.

## SA-3: Delivery Partner role removal

Base `/api/v1`, Bearer token. No new endpoints or request fields. A Super Admin can remove a Delivery Partner when no job is active. The partner becomes an Individual User, goes offline, and their balance is settled: if the platform owes them, a payout is created at once; if they owe more than they earned, they pay it online.

### What changed

| Endpoint | Change |
|---|---|
| `PUT /users/me/account-role`, `POST /upgrade-requests` | an approved Delivery Partner can no longer change role during an active delivery, a parcel return or an accepted run. When the change succeeds they go offline and any job offer they have not answered goes to someone else |
| `GET /me/payouts` | after a removal, can contain the final payout with `status` `draft`; it becomes `paid` when the admin pays it |
| `GET /me/dues`, `POST /me/dues/pay` | unchanged, and still work after the role is removed |
| `GET /me/courier/statement` and the other `/me/courier/...` endpoints | return 403 once the role is removed |

### Errors

| Endpoint | Status | Message |
|---|---|---|
| `PUT /users/me/account-role`, `POST /upgrade-requests` | 422 | `Finish your active delivery or run before you change your role` |
| `POST /me/courier/offers/{request_id}/accept`, `POST /me/courier/run-offers/{run_id}/accept` | 409 | `This request is no longer open` (existing error, now also when the role was just removed) |

### What the backend needs from the app

| When | Do |
|---|---|
| Notification `role_downgraded` | refresh `GET /auth/me`, stop sending location updates and leave the Delivery Partner screens |
| After that, for a former Delivery Partner | call `GET /me/dues`. If `amount_to_pay` is above 0, show it with a Pay button (`POST /me/dues/pay`, open `payment_url`). Otherwise call `GET /me/payouts` and show the final payout and its status |
| Role change returns the 422 above | show the message and keep the user on the Delivery Partner role |

## SA-4: Delivery Partner payouts and statements

Base `/api/v1`, Bearer token. On each payout day (every Monday or the 1st of the month, as the Super Admin sets it) every Delivery Partner with a balance gets one statement notification: earnings, COD dues, and either the next payout or the amount to pay. A Super Admin still creates and pays the payouts. A partner can now open a payout and see the jobs in it.

### What changed

| Endpoint | Change |
|---|---|
| `GET /me/payouts/{payout_id}` | **new.** One of my own payouts: the same fields as an item of `GET /me/payouts`, plus `payout_account` (masked bank / UPI details or `null`) and `earnings` (list, same item as `GET /me/earnings`). For each job show `reference_number`, `net_amount` (earned) and `dues_amount` (COD cash deducted) |
| `GET /me/payouts` | can now contain a payout with `payout_amount` `0.00` and `status` `paid`: earnings and COD dues were equal, so both are cleared and no money is sent. Its `method` and `payment_reference` are `null` |
| `GET /me/notifications` and push | two new types, `partner_statement_payout` and `partner_statement_to_pay`, with `entity_type` `partner_statement`. Delivery Partners no longer get `dues_statement`; other sellers still do |

### Errors

| Endpoint | Status | When |
|---|---|---|
| `GET /me/payouts/{payout_id}` | 404 | the payout does not exist or is not yours (business payouts are not opened here) |

### What the backend needs from the app

| When | Do |
|---|---|
| User taps a `partner_statement_payout` or `partner_statement_to_pay` notification | open the statement screen with `GET /me/courier/statement`. If it returns 403 (no longer a Delivery Partner), use `GET /me/dues` and `GET /me/payouts` instead |
| `amount_to_pay` is above 0 | show the Pay button (`POST /me/dues/pay`, open `payment_url`), as before |
| User taps a payout in the history | call `GET /me/payouts/{payout_id}` and list its jobs |
| A payout is `0.00` and `paid` | show "Settled against COD dues", not "Money sent" |
