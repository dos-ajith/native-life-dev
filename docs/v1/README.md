# Native Life — Workflow v1

The v1 plan, organised by role. Finish one role before starting the next.

Flow charts: [Whimsical v1](https://whimsical.com/DcqjuNeMqwosWry4xU5Wur) · Status: [progress.md](progress.md) · Pending decisions: [open-questions.md](open-questions.md)

## Order of work

| Step | Role | Workflow | Tasks |
|---|---|---|---|
| — | Overview, all roles | [workflow](00-overview/workflow.md) | — |
| 1 | Individual User | [workflow](01-individual-user/workflow.md) | [tasks](01-individual-user/tasks.md) |
| 2 | Promoter | [workflow](02-promoter/workflow.md) | [tasks](02-promoter/tasks.md) |
| 3 | Delivery Partner | [workflow](03-delivery-partner/workflow.md) | [tasks](03-delivery-partner/tasks.md) |
| 4 | Business / Service Provider | [workflow](04-business/workflow.md) | [tasks](04-business/tasks.md) |
| 5 | Club / Community | [workflow](05-club-community/workflow.md) | No changes |
| 6 | Native Admin | [workflow](06-native-admin/workflow.md) | [tasks](06-native-admin/tasks.md) |
| 7 | Super Admin | [workflow](07-super-admin/workflow.md) | [tasks](07-super-admin/tasks.md) |

Some flows cross roles. Each tasks file says which parts are built in a later step.

## Definition of done for every task

- Layering, messages, activity logging and response envelope follow [CLAUDE.md](../../CLAUDE.md).
- Schema changes have a reviewed Alembic migration and an updated [schema.dbml](../schema.dbml).
- New or changed endpoints have an `ApiTag` and a Postman entry.
- Permission changes are in `scripts/seed.py` and [roles-and-permissions.md](../roles-and-permissions.md).
- New business logic has tests; `ruff check .`, `mypy app` and `pytest` pass (known baseline failures aside).
- The flow tester [app.html](../../tools/api-tester/app.html) supports the change, and the task's flow is run through it in a browser.
- The role's file in [mobile/](mobile/README.md) has a section for the task.
- [progress.md](progress.md) is updated in the same change.
