# Roles and Permissions

Native Life has exactly seven roles. `scripts/seed.py` (`ROLE_DEFINITIONS`) is the
source of truth for their names and permissions; the slugs and canonical order
live in `app/core/permissions.py` (`RoleSlug`, `CANONICAL_ROLE_SLUGS`).

## Roles

| # | Slug | Name | Who | Selectable in the app | Verification |
|---|---|---|---|---|---|
| 1 | `super-admin` | Super Admin | Full backend administration | No | — |
| 2 | `native-admin` | Native Admin | Backend staff managing promoters | No | — |
| 3 | `individual-user` | Individual User | Default for every registration | Yes | Not required |
| 4 | `promoter` | Promoter | Figma card "Promoter" | Yes | Required |
| 5 | `club-community` | Club / Community | Figma card "Club / Community" | Yes | Required |
| 6 | `business-service-provider` | Business / Service Provider | Figma card "Business / Service Provider" | Yes | Required |
| 7 | `delivery-partner` | Delivery Partner | Delivers orders with their own vehicle; renamed from `delivery-team` | Yes | Required |

The two combined Figma cards are one role each. Nothing in the backend treats
clubs differently from communities, or businesses differently from service
providers, so splitting them would only create duplicate roles.

## How roles combine

- Every regular account starts with `individual-user`. After selecting a
  Promoter, Club / Community, Business / Service Provider or Delivery Partner role the account
  holds both while verification is pending; when an admin approves the request,
  `individual-user` is removed and the verified role is the only one left.
  Switching roles or going back to Individual User re-adds the base role.
- `GET /api/v1/account-roles` lists only the five selectable roles. Super Admin
  and Native Admin can never be selected or requested through user-facing APIs.
- Selecting a role records the assignment immediately, but its permissions
  apply only once an admin approves it. Verification is tracked on that
  assignment (`user_has_roles.verified_at`) and never carries over to a newly
  selected role. While it is pending, the account holds only the permissions of
  `individual-user`, and `GET /auth/me` lists only approved roles in `roles`;
  the pending selection is reported in `account_role`.
- Admin accounts cannot select account roles.

## Permission matrix

SA = Super Admin, NA = Native Admin, IU = Individual User, PR = Promoter,
CC = Club / Community, BS = Business / Service Provider, DP = Delivery Partner. Super Admin is also
granted every permission in code (`authorization_service._role_grants`), so it
keeps full access even if a new permission is added before the seeder runs.

| Permission | SA | NA | IU | PR | CC | BS | DP |
|---|---|---|---|---|---|---|---|
| `user.view` | ✓ | ✓ |  |  |  |  |  |
| `user.create` | ✓ |  |  |  |  |  |  |
| `user.update` | ✓ |  |  |  |  |  |  |
| `user.delete` | ✓ |  |  |  |  |  |  |
| `role.view` | ✓ |  |  |  |  |  |  |
| `role.create` | ✓ |  |  |  |  |  |  |
| `role.update` | ✓ |  |  |  |  |  |  |
| `role.delete` | ✓ |  |  |  |  |  |  |
| `permission.view` | ✓ |  |  |  |  |  |  |
| `permission.create` | ✓ |  |  |  |  |  |  |
| `permission.update` | ✓ |  |  |  |  |  |  |
| `permission.delete` | ✓ |  |  |  |  |  |  |
| `page.view` | ✓ |  |  |  |  |  |  |
| `page.read` | ✓ | ✓ | ✓ | ✓ | ✓ | ✓ | ✓ |
| `page.create` | ✓ |  |  |  |  |  |  |
| `page.update` | ✓ |  |  |  |  |  |  |
| `page.delete` | ✓ |  |  |  |  |  |  |
| `setting.view` | ✓ |  |  |  |  |  |  |
| `setting.create` | ✓ |  |  |  |  |  |  |
| `setting.update` | ✓ |  |  |  |  |  |  |
| `setting.delete` | ✓ |  |  |  |  |  |  |
| `publication_settings.view` | ✓ | ✓ |  |  |  |  |  |
| `delivery_partner_settings.view` | ✓ | ✓ |  |  |  |  |  |
| `participation_settings.view` | ✓ | ✓ |  |  |  |  |  |
| `geography.import` | ✓ |  |  |  |  |  |  |
| `post.view` | ✓ | ✓ | ✓ | ✓ | ✓ | ✓ | ✓ |
| `post.create` | ✓ |  | ✓ | ✓ | ✓ | ✓ | ✓ |
| `post.create_any` | ✓ | ✓ |  |  |  |  |  |
| `post.view_any` | ✓ | ✓ |  |  |  |  |  |
| `post.update_any` | ✓ |  |  |  |  |  |  |
| `post.delete_any` | ✓ |  |  |  |  |  |  |
| `post.block` | ✓ | ✓ |  |  |  |  |  |
| `post.like` | ✓ |  | ✓ | ✓ | ✓ | ✓ | ✓ |
| `post.comment` | ✓ |  | ✓ | ✓ | ✓ | ✓ | ✓ |
| `post.share` | ✓ |  | ✓ | ✓ | ✓ | ✓ | ✓ |
| `post.save` | ✓ |  | ✓ | ✓ | ✓ | ✓ | ✓ |
| `events.view` | ✓ | ✓ | ✓ | ✓ | ✓ | ✓ | ✓ |
| `events.create` | ✓ | ✓ | ✓ | ✓ | ✓ | ✓ | ✓ |
| `events.update_any` | ✓ | ✓ |  |  |  |  |  |
| `events.delete_any` | ✓ | ✓ |  |  |  |  |  |
| `events.feature` | ✓ | ✓ |  |  |  |  |  |
| `comment.delete_any` | ✓ |  |  |  |  |  |  |
| `category.suggest` | ✓ |  | ✓ | ✓ | ✓ | ✓ | ✓ |
| `category.view_pending` | ✓ |  |  |  |  |  |  |
| `category.approve` | ✓ |  |  |  |  |  |  |
| `category.reject` | ✓ |  |  |  |  |  |  |
| `category.create` | ✓ |  |  |  |  |  |  |
| `category.update` | ✓ |  |  |  |  |  |  |
| `category.delete` | ✓ |  |  |  |  |  |  |
| `community.create` |  |  |  |  | ✓ |  |  |
| `community.view_pending` | ✓ | ✓ |  |  |  |  |  |
| `community.approve` | ✓ | ✓ |  |  |  |  |  |
| `community.reject` | ✓ | ✓ |  |  |  |  |  |
| `business.create` | ✓ |  |  |  |  | ✓ |  |
| `business.search` | ✓ |  |  | ✓ |  |  |  |
| `business.view_any` | ✓ |  |  |  |  |  |  |
| `business.update_any` | ✓ |  |  |  |  |  |  |
| `business.delete_any` | ✓ |  |  |  |  |  |  |
| `business.escalate` | ✓ | ✓ |  |  |  |  |  |
| `business.create_any` | ✓ | ✓ |  |  |  |  |  |
| `earning.view_any` | ✓ |  |  |  |  |  |  |
| `payout.manage` | ✓ |  |  |  |  |  |  |
| `booking.refund.view` | ✓ |  |  |  |  |  |  |
| `booking.refund.manage` | ✓ |  |  |  |  |  |  |
| `deal.create` | ✓ |  | ✓ | ✓ | ✓ | ✓ | ✓ |
| `deal.view_any` | ✓ |  |  |  |  |  |  |
| `deal.review_held` | ✓ |  |  |  |  |  |  |
| `seller_verification.review` | ✓ |  |  |  |  |  |  |
| `role_upgrade_request.create` | ✓ |  | ✓ | ✓ | ✓ | ✓ | ✓ |
| `role_upgrade_request.view_own` | ✓ |  | ✓ | ✓ | ✓ | ✓ | ✓ |
| `role_upgrade_request.view_any` | ✓ |  |  |  |  |  |  |
| `role_upgrade_request.review_promoter` | ✓ | ✓ |  |  |  |  |  |
| `role_upgrade_request.approve` | ✓ |  |  |  |  |  |  |
| `role_upgrade_request.reject` | ✓ |  |  |  |  |  |  |
| `delivery_partner.review` | ✓ | ✓ |  |  |  |  |  |
| `delivery_partner.view` | ✓ | ✓ |  |  |  |  |  |
| `delivery_partner.suspend` | ✓ | ✓ |  |  |  |  |  |
| `delivery_cash.mark_received` | ✓ |  |  |  |  |  |  |
| `escalation.view` | ✓ | ✓ |  |  |  |  |  |
| `escalation.manage` | ✓ | ✓ |  |  |  |  |  |
| `rating_report.view` | ✓ | ✓ |  |  |  |  |  |
| `rating_report.manage` | ✓ | ✓ |  |  |  |  |  |
| `dashboard.view_operations` | ✓ |  |  |  |  |  |  |
| `role_management.view` | ✓ | ✓ |  |  |  |  |  |
| `role_management.upgrade` | ✓ | ✓ |  |  |  |  |  |
| `role_management.downgrade` | ✓ | ✓ |  |  |  |  |  |
| `role_management.downgrade_delivery_partner` | ✓ |  |  |  |  |  |  |
| `account_role_document.manage` | ✓ |  |  |  |  |  |  |

## Ownership

Permissions decide *what* a role may do; ownership decides *which records*.
Posts, comments, businesses (and their images and documents) can only be
changed by their owner unless the caller holds the matching `*_any`
permission, which only Super Admin has.

## Deal acceptance

Who may accept or decline a submitted deal is not a permission. Only a verified
Promoter (`user_has_roles.verified_at`) may. A submitted deal is offered to one
nearby Promoter at a time, and only that Promoter can answer. Deals submitted
before one-at-a-time requests keep their invitations until their
`acceptance_deadline`; an invitee must still be active, have the deal's village as
their primary native place, not be the deal's creator and hold an open
invitation, rechecked on every accept or decline. Creating deals (`deal.create`)
is independent of this rule.

A deal without a business also needs a nearby business to take part. Its Promoter
can publish it only after a business accepts; a Promoter's own deal is published
by that acceptance.

## Deal participation requests

Answering a participation request is not a permission either. The deal is offered
to one nearby business at a time, and only the owner of the business being asked
can see, accept or decline the request. Once accepted, only that owner can list
the deal under `/me/participating-deals` and mark the seller's stock as received.

## Escalation queue

A search that nobody accepts (Promoter, business or Delivery Partner) and an
instant order a partner cancelled land in `/admin/escalations`. `escalation.view`
lists and opens them; `escalation.manage` lists eligible candidates, retries, picks
and closes. A Native Admin sees only escalations of the village they administer,
Super Admin sees and acts on all of them and can filter by village, and any other
role with the permission sees none.

A retry or pick of a deal submits the creator's draft again on their behalf, with
the checks of a normal submit. The picked candidate still has to accept.

## Reported reviews

The person who was rated (business owner, deal seller, Promoter or Delivery Partner; the
seller of an individual deal also gets a rating of their own)
lists the reviews they received under `/me/received-ratings`, without the buyer's name
or order number, and can report each one once with a reason.

Reports land in `/admin/rating-reports`. `rating_report.view` lists and opens them;
`rating_report.manage` accepts a report (hide the text, mark the review invalid, or
both) or dismisses it, always with a note. Hidden text still counts in the average; an
invalid review does not. A report belongs to the village of the rated business or deal,
otherwise to the reporter's primary native place. A Native Admin sees only their
village, Super Admin sees all, and nobody decides on a review they wrote or reported.

## Delivery Partner management

`/admin/delivery-partners` shows ratings, accepted and cancelled instant orders of the
last 90 days, cash in hand and dues. `delivery_partner.view` lists and opens partners;
`delivery_partner.suspend` suspends and reactivates them, always with a reason. A
Native Admin sees only partners whose primary native place is their village, Super
Admin sees all.

A suspended partner is taken offline, gets no offers and cannot go online. An offer
still waiting for their answer moves to the next partner. Work they already accepted
can be finished. Removing the role stays with `role_management.downgrade_delivery_partner`.

## Operations dashboard

`GET /admin/dashboard/operations` needs `dashboard.view_operations` (Super Admin only)
and covers every village: Delivery Partners online, open escalations, partner cash,
deals waiting for an answer, and delivery health.

- Online partners are counted under their primary native place.
- Platform cash includes former partners who still owe it. The over-limit list has
  current partners only, because only they can be offered work.
- Acceptance time runs from the first offer of a search to the acceptance. It and the
  cancellation rate cover the last 90 days; the rate is the share of accepted instant
  orders the partner then cancelled.
- Average ratings cover all time and leave out reviews marked invalid.

## Role management

Admins change a user's role directly, without a request: list and search users,
upgrade one to a verified role, or downgrade back to Individual User. The four
`role_management.*` permissions can be granted to any role, so a custom role
(for example Support) can run this module.

- Upgrade needs `role_management.upgrade`. The user must hold no role yet; the
  role must be a verified one (Promoter, Delivery Partner, Club / Community,
  Business). Pending requests of that user are cancelled.
- Downgrade needs `role_management.downgrade` and a written reason.
  Downgrading a Delivery Partner also needs
  `role_management.downgrade_delivery_partner` (Super Admin only by default). It
  takes them offline, moves a job offer they have not answered to the next partner,
  and creates a draft payout of their earnings minus COD dues. If they owe as much
  or more there is no payout, and they can still pay the debt online.
- A Delivery Partner can be removed only here: the general user role editor refuses
  it. A partner who switches to another role in the app follows the same rule about
  active jobs, and their balance stays under payouts due.
- A downgrade is refused while work is open: a Delivery Partner on a job, a
  Promoter with open route orders or a deal in review, a Business with active
  orders.
- Native Admin sees only users whose primary native place is a village they
  administer, and can only grant Promoter and Delivery Partner.
- Nobody changes their own role or an admin's.
- The affected user gets a `role_upgraded` or `role_downgraded` notification.

## Verification review

- Super Admin (`role_upgrade_request.view_any` / `approve` / `reject`) reviews
  every verification request.
- Native Admin (`role_upgrade_request.review_promoter`) lists, opens, approves
  and rejects **Promoter** requests; other requests, apart from the Delivery
  Partner ones below, return 404 for it.
- Nobody can review their own request.
- Native Admin (`delivery_partner.review`) reviews Delivery Partner requests and
  vehicles, only for users whose primary native place is the village they
  administer. Super Admin reviews all of them, including users with no primary
  native place. Both are notified of new requests and submitted vehicles.
- The same permission and village scope let them list route runs whose Promoter
  has not received the run's cash and finish such a run with a reason
  (`/admin/delivery-route-runs`).
- `seller_verification.review` lists, opens, approves or asks for a change on seller
  and farm fresh verifications (`/admin/seller-verifications`,
  `/admin/farm-verifications`). No role but Super Admin has it by default; Super
  Admin grants it to a role such as Native Admin, who then sees and is notified
  about only sellers whose primary native place is the village they administer.
- `deal.review_held` publishes or rejects, with a reason, deals held because the
  seller's recent ratings are low (`/admin/deals/{deal_id}/review/publish` and
  `/review/reject`), and lists them through `/admin/deals?status=held_for_review`.
  Only Super Admin has it by default; it can be granted to a role such as Native
  Admin. Holders are notified of each held deal.
- `delivery_cash.mark_received` lets an admin list a Delivery Partner's
  unreceived COD cash per Promoter and mark it received on the Promoter's
  behalf with a reason (`/admin/delivery-cash`). It uses the same village
  scope. No role but Super Admin has it by default; Super Admin grants it to a
  role such as Native Admin with `PUT /admin/roles/update/{role_id}/permissions`.
- Courier endpoints need the approved role. Promoters no longer add delivery
  team accounts; the `delivery_team.*` permissions were removed in DP-18.

## Privilege-escalation guards

These are enforced in the service layer, independently of permissions, so a
misconfigured role still cannot escalate:

- Only a Super Admin can grant or remove `super-admin` or `native-admin`
  (`UserService._ensure_can_change_roles`).
- Only a Super Admin can update, re-image, delete or change the roles of a
  Super Admin account (`UserService._ensure_can_modify`).
- Only a Super Admin can change an admin role's details or permissions
  (`RoleService._ensure_can_change`).
- The seven built-in roles cannot be deleted.

## Migrating from the legacy roles

Migration `5c5c2fb4090a_consolidate_final_role_model` maps the old roles:

| Legacy slug | Becomes | Notes |
|---|---|---|
| `public-user` | `individual-user` | Same row, so every assignment is kept |
| `business-profile` | `business-service-provider` | Same row; assignments and verification kept |
| `service-provider` | `business-service-provider` | Merged; existing verification kept |
| `club` | `club-community` | Same row (or merged) |
| `community` | `club-community` | Merged; a duplicate pending request is cancelled |
| `public-authority` | retired | Holders get `individual-user` unless they hold an admin role; pending requests cancelled |
| `delivery-team-member` | retired | Same as `public-authority` |

Request history is never deleted: `role_upgrade_requests.requested_role_id`
is set to `NULL` (and the request shown without a role) when its role is
retired. The downgrade refuses to run while such rows exist, and it does not
recreate retired or merged roles.

After `alembic upgrade head`, run `python -m scripts.seed` so each role's
permissions match this document (for example, to strip Native Admin's former
full access).
