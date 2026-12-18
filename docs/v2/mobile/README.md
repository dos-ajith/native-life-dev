# Native Life v2: mobile app changes

Backend changes the mobile app needs for the v2 deal flow, one file per role. Each file has a section per task (`## V2-DC-1: ...`), newest at the bottom. A file is created with the role's first task.

| File | Role |
|---|---|
| `01-deal-creator.md` | Deal creator |
| `02-super-admin.md` | Super Admin |
| `03-promoter.md` | Promoter |
| `04-business.md` | Business Partner |
| `05-buyer.md` | Buyer |
| `06-delivery-partner.md` | Delivery Partner |

How to use it: give a task section to the mobile developer or their coding assistant with "Update the app for this section. Use only the endpoints, fields and errors listed; ask the backend team if something is missing."

All endpoints are under `/api/v1` and need a Bearer token unless a section says otherwise. Swagger at `/docs` has the full request and response shapes.
