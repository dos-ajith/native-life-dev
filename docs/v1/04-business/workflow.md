# Business / Service Provider — workflow

Board: [5. Business](https://whimsical.com/FFCUezSw4pUhwbsDEGccMZ)

## 5A Setting up the business

```mermaid
flowchart TD
  S([Start: Business role approved]) --> C["Create business: category · images · documents"]
  C --> L["Pin location on map, required<br/>= default deal hub + pickup point"]
  L -->|submit| V{Native Admin verification}
  V -->|reject| R["Rejected with note"] -->|resubmit| C
  V -->|unsure| ES["Escalated to Super Admin"] --> SA{Super Admin decides}
  SA -->|reject| R
  SA -->|approve| AC["Business ACTIVE"]
  V -->|approve| AC
  AC --> PL["Enable plugins: products · packages and bookings"]
  PL --> E([End: ready to sell])
```

## 5B Deals on my business

```mermaid
flowchart TD
  S([Start: Business ACTIVE]) --> W{Who creates the deal?}
  W -->|me| C["I create a deal"] --> H["Hub defaults to my location"]
  H --> R["Publication request → nearest Promoter, one at a time"]
  R --> A{Promoter accepted?}
  A -->|none left| D["Back to draft, me + Native Admin notified"] --> E1([End: deal not live])
  A -->|yes| P["Deal published"]
  W -->|a Promoter| PC["Promoter creates it and publishes directly"] --> MR{My review}
  MR -->|approve| P
  MR -->|reject| E1
  MR -->|block| BL["I block it → Promoter requests republish"] -->|republish request| MR
  P --> E2([End: deal live])
```

## 5C Participation request

```mermaid
flowchart TD
  S([Start: individual seller submits a deal]) --> R["Nearest active business in the deal's category<br/>ranked by distance + ratings, one at a time"]
  R --> A{I accept within timeout?}
  A -->|decline / timeout| N["Goes to next business<br/>none left: draft, creator + Native Admin notified"] --> E1([End: request passed on])
  A -->|accept| P["I'm the participant<br/>hub moves to me, seller drops stock here"]
  P --> PB["Promoter publishes after their approval"]
  PB --> H["Delivery Partner collection and self pickup happen here"]
  H --> C["Participation commission per order, admin rate"]
  C --> E2([End: deal backed by my business])
```

## 5D Orders and handover

```mermaid
flowchart TD
  S([Start: new order]) --> C["Confirm · pack"]
  C --> O{Delivery option?}
  O -->|self pickup| SP["Buyer or representative collects with OTP"]
  O -->|instant / route| DP["Delivery Partner shows pickup OTP, I enter it<br/>order picked up, buyer notified"]
  DP --> D{Delivered?}
  D -->|not reachable| F["Item returned to my business<br/>buyer collects here or cancels"]
  F -->|buyer collects| SP
  D -->|yes| EA["Earnings, platform fee deducted<br/>+ participation commission → payouts · COD dues"]
  SP --> EA
  EA --> R["Buyers rate my business<br/>shown on profile, affects participation priority"]
  R --> E([End: order complete])
```

## 5E Service bookings

```mermaid
flowchart TD
  S([Start: package booked]) --> D{Booking decision}
  D -->|confirm| C["Confirm → deliver service → mark complete"]
  D -->|reject| X["Refund per cancellation policy, admin processes"]
  C -->|cancelled| X
  C --> EA["Business earnings, platform fee deducted"] --> E1([End: booking complete])
  X --> E2([End: booking refunded])
```
