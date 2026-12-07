# Delivery Partner — workflow

Board: [4. Delivery Partner](https://whimsical.com/9GGmXVsrXFBfGBzZVmj6KR) · route creation: [3C on the Promoter board](../02-promoter/workflow.md)

## 4A Becoming a Delivery Partner

```mermaid
flowchart TD
  S([Start: Individual User]) --> R["Role upgrade request: Delivery Partner"]
  R --> A{Approved by an enabled approver?}
  A -->|no| ST["Stays Individual User"] --> E1([End: request rejected])
  A -->|yes| V["Add own vehicle details<br/>+ vehicle documents + driving licence"]
  V --> D{Documents verified?}
  D -->|no| RJ["Rejected with reason → re-upload"] --> V
  D -->|yes| E2([End: can go online])
```

## 4B Going online and offers

```mermaid
flowchart TD
  S([Start: Delivery Partner home]) --> T["Go-online toggle, live GPS every few seconds"]
  T --> G{GPS still updating?}
  G -->|no| OFF["Auto-offline after admin-set minutes"] --> E1([End: offline])
  G -->|yes| OF["Offer arrives: route run or instant order<br/>only while free, one active job<br/>ranked by GPS + performance"]
  OF --> A{Accept within timeout?}
  A -->|reject / timeout| NX["Offer moves to next Delivery Partner"] -->|wait for next offer| OF
  A -->|accept| BU["Busy, no new offers until done"]
  BU --> J{Which job?}
  J -->|instant| I["Instant order, 4C"]
  J -->|route| RT["Route run, 4D"]
  I --> E2([End: job done, free again])
  RT --> E2
```

## 4C Instant order

```mermaid
flowchart TD
  S([Start: instant order accepted]) --> L["Order locked to me<br/>pickup point + drop address"]
  L --> Q{Still doing it?}
  Q -->|I cancel| C["Stays cancelled, not re-offered<br/>buyer + Native Admin notified, my priority drops"] --> E1([End: order cancelled])
  Q -->|yes| P["Collect at pickup point<br/>show pickup OTP to business"]
  P --> D{At the door}
  D -->|reached| OK["OTP from buyer / representative<br/>handover proof · collect COD"] --> E2([End: delivered])
  D -->|not reachable| N["Attempt + photo, return item to pickup point<br/>I'm paid for the trip"] --> E3([End: returned to pickup point])
```

## 4D Route run

```mermaid
flowchart TD
  S([Start: route run accepted]) --> A["Auto-assigned to that run only<br/>Promoter notified"]
  A --> R["Start run, location sharing ON"]
  R --> N{Next stop}
  N -->|delivered| D["OTP · proof · collect COD"]
  N -->|not reachable| AT["Attempted, rescheduled to another day"]
  N -->|failed| F["Failed, returned to seller"]
  D --> M{More stops?}
  AT --> M
  F --> M
  M -->|yes| N
  M -->|no| CA["Hand route COD cash to the run's Promoter"]
  CA --> FN["Finish run, location sharing OFF"]
  FN --> E([End: run complete])
```

## 4E Getting paid

```mermaid
flowchart TD
  S([Start: job completed]) --> EA["Earnings = km × admin rate<br/>km calculated by the system"]
  EA --> C{Instant COD collected?}
  C -->|yes| DU["Added to my platform dues"]
  DU --> L{Cash in hand over limit?}
  L -->|yes| BL["No new instant offers until dues are paid"] --> ST
  L -->|no| ST
  C -->|no| ST["Payout statement: earnings − COD dues = net"]
  ST --> M{Dues more than earnings?}
  M -->|yes| PB["I pay the balance online"]
  M -->|no| PM["Platform pays me on payout frequency"]
  PB --> UP["Buyer ratings + my cancellations update my priority"]
  PM --> UP
  UP --> E([End: paid])
```
