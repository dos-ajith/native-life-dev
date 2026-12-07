# Overview — all roles

Board: [1. Overview](https://whimsical.com/RB1XJhA7eFLEKdHYoNjqKN) · [9. Deal Journey](https://whimsical.com/EHbmJPByk4T9LrPwprLUh9)

## 1A Getting a role

```mermaid
flowchart TD
  S([Start: visitor downloads the app]) --> L["Sign up / login<br/>Email · Phone OTP · Google"]
  L --> O["Onboarding<br/>profile · native places · location · Aadhaar"]
  O --> IU["Individual User<br/>buy, sell, social"]
  IU --> W{Wants more access?}
  W -->|no| E([End: user works in their role])
  W -->|yes| R["Role upgrade request + documents<br/>Promoter · Club · Business · Delivery Partner"]
  R --> A{"Approved by an enabled approver?<br/>Native Admin / Super Admin"}
  A -->|no| ST["Stays Individual User"] --> E
  A -->|yes| WR{Which role?}
  WR --> P["Promoter<br/>sets saved location"] --> E
  WR --> C["Club / Community<br/>creates community"] --> E
  WR --> B["Business<br/>pins location → verification"] --> E
  WR --> D["Delivery Partner<br/>vehicle + documents + licence → verification"] --> E
```

## 1B Overall start-to-end flow

```mermaid
flowchart TD
  S([Start: creator makes a deal]) --> H["Pin deal hub on map<br/>business deal: business location"]
  H --> W{Who created it?}
  W -->|individual| I["Business participation request<br/>+ Promoter review request, in parallel"]
  W -->|business| B["Business owner:<br/>request to nearest Promoter"]
  W -->|promoter| P["Promoter for a business:<br/>publishes directly, owner can review"]
  I --> A{All approvals in?}
  B --> A
  A -->|no one accepts| DR["Back to draft<br/>creator + Native Admin notified"] --> E1([End: deal not published])
  A -->|yes| PUB["Deal published globally"]
  P --> PUB
  PUB --> CO["Buyer joins deal → checkout<br/>online or COD"]
  CO --> O{Delivery option?}
  O -->|self pickup| SP["Self pickup at the deal hub, OTP"]
  O -->|instant| IN["Delivery Partners offered one at a time<br/>GPS + performance"]
  O -->|route| RT["Joins the Promoter's next route run"]
  IN --> F{Delivery Partner found?}
  RT --> F
  F -->|yes| DL["Delivery Partner collects at hub<br/>delivers with OTP"]
  F -->|no| N["Buyer + Native Admin notified<br/>self pickup or cancel"]
  N -->|self pickup| SP
  SP --> RA["Buyer rates deal, Promoter,<br/>Delivery Partner and Business"]
  DL --> RA
  RA --> E2([End: order complete])
```
