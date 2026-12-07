# Promoter — workflow

Board: [3. Promoter](https://whimsical.com/LViFmrvUfcDkUtktBomEKe)

## 3A Deal publication request

```mermaid
flowchart TD
  S([Start: Promoter role approved]) --> L["Set my saved location"]
  L --> R["Publication request arrives<br/>nearest Promoter by saved location + performance<br/>within max km, one at a time"]
  R --> A{Accept within timeout?}
  A -->|reject / timeout| NX["Goes to next Promoter<br/>none left: back to draft, creator + Native Admin notified"] --> E1([End: request passed on])
  A -->|accept| ED["Review and edit the deal<br/>add / remove delivery options"]
  ED --> B{"Business accepted?<br/>individual seller deals"}
  B -->|pending| W["Publish blocked until Business accepts"] --> B
  B -->|yes / not needed| P["Publish globally"]
  P --> RA["Buyers rate me, low ratings lower my priority"]
  RA --> E2([End: deal live])
```

## 3B Creating a deal for a business

```mermaid
flowchart TD
  S([Start: Create deal]) --> C["Create deal for a business in my primary village"]
  C --> H["Hub defaults to the business location"]
  H --> P["I publish directly, no other Promoter request"]
  P --> R{Business owner review}
  R -->|approve| E1([End: deal live])
  R -->|reject| E2([End: deal blocked])
  R -->|block| Q["Owner blocks deal → I request republish"]
  Q -->|republish request| R
```

## 3C Route delivery (standing orders)

Built in the [Delivery Partner step](../03-delivery-partner/tasks.md), because it needs Delivery Partners.

```mermaid
flowchart TD
  S([Start: Routes]) --> C["Create route: set start point + end point on map"]
  C --> O["Buyers place route orders<br/>COD placed / paid online"]
  O --> ST["Stops auto-generated from the buyers'<br/>delivery locations, ordered start → end"]
  ST --> J["Orders auto-join the next run"]
  J --> OF["Run offered to Delivery Partners one at a time<br/>native place = route village + live GPS near route start"]
  OF --> A{Delivery Partner accepts?}
  A -->|yes| AS["Auto-assigned to this run, I'm notified"]
  A -->|no| NX["Next Delivery Partner, or after timeout"]
  NX -->|more| OF
  NX -->|none left| NO["Me + Native Admin notified<br/>buyers told of delay"]
  NO --> RT{Retry?}
  RT -->|yes| OF
  RT -->|no| E1([End: buyers switch to self pickup or cancel])
  AS --> D["Delivers stop by stop with OTP<br/>I see live location + run state"]
  D --> CA["Route COD cash handed to me"]
  CA --> EA["Promoter commission → payouts"]
  EA --> E2([End: run complete, paid])
```

## 3D Deal hold

```mermaid
flowchart TD
  S([Start: accepted deal is live]) --> Q{Problem with the deal?}
  Q -->|no| E1([End: deal stays live])
  Q -->|yes| H["Put on hold, reason required"]
  H --> O["No new joins or orders<br/>creator + owner notified"]
  O --> W{Who put the hold?}
  W -->|me| R["I release my hold"]
  W -->|admin| AD["Only an admin can release"]
  R --> E2([End: deal published again])
  AD --> E2
```
