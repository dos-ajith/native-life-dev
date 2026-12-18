# v2 deal flow

Board: [v2-dealflow (updated)](https://whimsical.com/QnMRd9JWaQJxUyUfAEPGNi). Open points are marked with their question in [open-questions.md](open-questions.md).

## 1. Seller verification

```mermaid
flowchart TD
  S([Start: create deal]) --> V{"Is the creator verified?<br/>an approved Promoter or a deal for a verified business counts"}
  V -->|yes| C[Create deal]
  V -->|no| D[Upload documents and link bank account]
  D --> F["Farm fresh verification<br/>optional, only for pre-booking on a bulk deal"]
  F --> SB[Submit for verification]
  SB --> A{"Super Admin, or an admin with the review permission, reviews"}
  A -->|needs a change| X[Fix and resend] --> SB
  A -->|approved| C
```

## 2. Deal creation

```mermaid
flowchart TD
  C[Create deal] --> T{Select deal type}
  T -->|deal| E["Enter deal details<br/>current deal creation"]
  T -->|bulk deal| P{Pre-booking option selected?}
  P -->|no| E
  P -->|yes| FF{Farm fresh verified?}
  FF -->|yes| AL[Allow pre-booking] --> E
  FF -->|no| NA["Verify the farm first,<br/>or continue without pre-booking"] --> P
  E --> W{Who delivers?}
  W -->|deal creator| R[Review]
  W -->|stock at the Business| O["Choose instant, self pickup<br/>or ask for route delivery"] --> R
  W -->|Delivery Partner directly| R
  R --> SU[Submit]
```

## 3. Submit and publish

```mermaid
flowchart TD
  SU[Submit] --> FD{Seller's first deal?}
  FD -->|no| H[Check seller history based on ratings] --> W{Who delivers?}
  FD -->|yes: skip the check| W
  W -->|stock at the Business| N["Business and Promoter notified"]
  N --> BA{Both accept?}
  BA -->|yes| PUB[Deal is published]
  BA -->|no| DR["Back to draft, as today"]
  PUB --> HB[Business collects the stock and acts as the hub]
  PUB --> RT["Promoter confirms route delivery and assigns a route,<br/>if the seller asked for it (V2-Q11)"]
  W -->|deal creator or Delivery Partner| NR{Negative ratings or reviews?}
  NR -->|no| PUB
  NR -->|yes| HO[Hold the deal for admin review] --> AD{Super Admin reviews}
  AD -->|publish| PUB
  AD -->|"reject with a reason"| RJ["Back to draft, seller notified with the reason"]
```

## 4. Orders and delivery

```mermaid
flowchart TD
  J[Buyer joins the deal] --> PO[Places the order] --> W{Who delivers?}
  W -->|deal creator| CD{Delivery option}
  CD -->|instant| CO[Deal creator delivers with buyer OTP]
  CD -->|"group: deal ends or minimum joiners reached"| CO
  W -->|stock at the Business| BD{Delivery option}
  BD -->|self pickup| SP["Buyer collects from the Business with OTP, as today"]
  BD -->|instant| IP["Nearby Delivery Partner, current flow"]
  BD -->|"route, if the Promoter confirmed it"| RP[Delivery Partner assigned to the route]
  IP --> PB[Pick up from the Business with OTP]
  RP --> PB
  W -->|Delivery Partner directly| DE[Deal ends] --> RQ[Request to a nearby Delivery Partner]
  RQ --> PS[Pick up from the seller with OTP]
  PB --> DL[Deliver to the buyer with OTP]
  PS --> DL
  CO --> RC[Buyer receives the order]
  SP --> RC
  DL --> RC
  RC --> RV[Buyer reviews and rates the seller and the Delivery Partner]
```
