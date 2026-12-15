# Native Life v1: mobile app changes

Backend changes the mobile app needs for v1, one file per role. Each file has a section per task (`## IU-4: ...`), newest at the bottom.

| File | Role |
|---|---|
| [01-individual-user.md](01-individual-user.md) | Individual User |
| [02-promoter.md](02-promoter.md) | Promoter |
| [03-delivery-partner.md](03-delivery-partner.md) | Delivery Partner |
| [04-business.md](04-business.md) | Business / Service Provider |
| [06-native-admin.md](06-native-admin.md) | Native Admin |
| [07-super-admin.md](07-super-admin.md) | Super Admin |
| [deals-guide.md](deals-guide.md) | Deals from creation to payout, all roles |

How to use it: give a task section to the mobile developer or their coding assistant with "Update the app for this section. Use only the endpoints, fields and errors listed; ask the backend team if something is missing."

All endpoints are under `/api/v1` and need a Bearer token unless a section says otherwise. Swagger at `/docs` has the full request and response shapes.
