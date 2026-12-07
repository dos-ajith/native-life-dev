# Super Admin — workflow

Board: [8. Super Admin](https://whimsical.com/VLq62XP7jiew12X4UdJCpF)

## 8A Monitor the platform

```mermaid
flowchart TD
  S([Start: Super Admin login]) --> D["Dashboard: partners online by village · open escalations<br/>cash outstanding · over-limit partners · deal and delivery health"]
  D --> A{Anything needs action?}
  A -->|yes| Q["Open the right queue"] --> L["Activity logs"]
  A -->|no| L
  L --> E([End: platform monitored])
```

## 8B Final approvals and escalations

```mermaid
flowchart TD
  S([Start: item waiting for review]) --> W{What is it?}
  W -->|role| D{Decide}
  W -->|escalated business| D
  W -->|community / category / native place| D
  W -->|escalation| X["Retry · pick · close with note"] --> E([End: decision recorded])
  D -->|approve| A["Approve"] --> E
  D -->|reject| R["Reject with note"] --> E
```

## 8C Delivery Partner role removal

```mermaid
flowchart TD
  S([Start: remove a Delivery Partner]) --> Q{Active instant order or started run?}
  Q -->|yes| B["Blocked until the job is done"] --> E1([End: not removed yet])
  Q -->|no| R["Enter reason, partner set offline"]
  R --> P["Final payout: earnings − COD dues"]
  P --> N["Partner notified, stays Individual User"] --> E2([End: removed])
```

## 8D Global settings and ranking

```mermaid
flowchart TD
  S([Start: Settings]) --> G["max km · service radius · timeouts · auto-offline minutes<br/>rate per km · cash-in-hand limit · participation commission"]
  G --> W["Ranking weights: distance + rating + cancellations<br/>separate for partners, Promoters, businesses"]
  W --> SV["Save, applies to new requests; Native Admins view"] --> E([End: settings live])
```

## 8E Finance and payouts

```mermaid
flowchart TD
  S([Start: payout cycle]) --> ST["Statements per partner / Promoter / business<br/>earnings − COD dues = net"] --> N{Net positive?}
  N -->|yes| P["Create payout → mark paid / failed"]
  N -->|no| B["Payee pays the balance online → mark dues paid"]
  P --> R["Process pending booking refunds"]
  B --> R
  R --> E([End: cycle settled])
```
