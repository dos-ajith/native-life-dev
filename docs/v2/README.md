# Native Life — v2 deal flow

A new way to create, publish and deliver deals. v2 changes only the deal flow; everything else stays as built in [v1](../v1/README.md).

Flow chart: [Whimsical v2 (updated)](https://whimsical.com/QnMRd9JWaQJxUyUfAEPGNi) · Text version: [workflow.md](workflow.md) · Status: [progress.md](progress.md) · Decisions: [open-questions.md](open-questions.md)

Seller screens: [Create Deal design](https://claude.ai/artifact/2z1SGMKeQD2ApkMasXo8qb#page-dcb81aee8d83). Where the design and the workflow differ, the workflow wins.

## Tasks by role

| Role | Tasks | Count |
|---|---|---|
| Deal creator | [tasks](tasks/01-deal-creator.md) | 10 |
| Super Admin | [tasks](tasks/02-super-admin.md) | 4 |
| Promoter | [tasks](tasks/03-promoter.md) | 2 |
| Business Partner | [tasks](tasks/04-business.md) | 1 |
| Buyer | [tasks](tasks/05-buyer.md) | 3 |
| Delivery Partner | [tasks](tasks/06-delivery-partner.md) | 2 |

Build in the order listed in [progress.md](progress.md#build-order), not one role at a time: for example, sellers cannot be verified until the Super Admin review exists. Use `/v2-next`, one task at a time, on `feature/v2-deal-flow`.

## Definition of done for every task

- Layering, messages, activity logging and response envelope follow [CLAUDE.md](../../CLAUDE.md).
- Schema changes have a reviewed Alembic migration and an updated [schema.dbml](../schema.dbml).
- New or changed endpoints have an `ApiTag` and a Postman entry.
- Permission changes are in `scripts/seed.py` and [roles-and-permissions.md](../roles-and-permissions.md).
- New business logic has tests; `ruff check .`, `mypy app` and the task's tests pass.
- Deals and orders created before the change keep working.
- The flow tester [app.html](../../tools/api-tester/app.html) supports the change, and the task's flow is run through it in a browser.
- The role's file in [mobile/](mobile/README.md) has a section for the task.
- [progress.md](progress.md) is updated in the same change.

## Not planned

The seller design has a six-step status checklist on each deal card, with a date per step. It is not in the v2 flow, so it has no task.
