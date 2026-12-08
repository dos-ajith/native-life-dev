# Mobile prompt: Promoter

Give this file to the mobile developer or their coding assistant: "Update the app for the task section below. Use only the endpoints, fields and errors listed; ask the backend team if something is missing."

## PR-1: Publication settings

No mobile change: this adds admin settings and a read-only admin endpoint only.

## PR-2: Ranking service

No mobile change: internal Promoter ranking, with no new or changed endpoints.

## PR-3: One-at-a-time offers

No mobile change: internal offer handling, with no new or changed endpoints. It reaches the app with PR-7.

## PR-4: Timeout processing

No mobile change: a server job that moves unanswered requests on, with no new or changed endpoints. It reaches the app with PR-7.

## PR-5: Escalations

No mobile change: admins only get a new `deal_publication_escalated` notification (entity is the deal), with no new or changed endpoints. It is first sent with PR-7.
