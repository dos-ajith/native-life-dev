# Native Admin — workflow

Board: [7. Native Admin](https://whimsical.com/8SaABDxqbKdRmUAYRGZmGN)

## 7A Role requests

```mermaid
flowchart TD
  S([Start: role request from a user in my villages]) --> W{Which role?}
  W -->|promoter| A{Approve?}
  W -->|community| A
  W -->|Delivery Partner| A
  A -->|no| R["Reject with note, stays Individual User"] --> E1([End: request rejected])
  A -->|yes| D{Delivery Partner?}
  D -->|no| E2([End: role active])
  D -->|yes| V["Verify vehicle, documents and licence"] --> OK{Documents OK?}
  OK -->|no| RU["Reject with reason → re-upload"] --> V
  OK -->|yes, can go online| E2
```

## 7B Business verification

```mermaid
flowchart TD
  S([Start: business submitted]) --> C["Check documents + pinned location"] --> D{Decide}
  D -->|approve| A["Business ACTIVE"] --> E1([End: business active])
  D -->|reject| R["Reject with note, owner resubmits"] --> E2([End: sent back to owner])
  D -->|unsure| X["Escalate to Super Admin"] --> E3([End: Super Admin decides])
```

## 7C Escalation queue

```mermaid
flowchart TD
  S([Start: escalation lands in my queue]) --> W["No Promoter · no business · no Delivery Partner<br/>for instant or route · partner cancelled"]
  W --> A{Action}
  A -->|retry| R["Retry the search"] --> AC{Accepted?}
  A -->|pick| P["Pick from eligible list, they still accept"] --> AC
  AC -->|no| A
  AC -->|yes| LG["Activity-logged"]
  A -->|close| CL["Close with a note"] --> LG
  LG --> E([End: escalation resolved])
```

## 7D Moderation

```mermaid
flowchart TD
  S([Start: content needs attention]) --> W{What is it?}
  W -->|deal| D["Hold with reason · release · unpublish if no joiners"]
  W -->|post| P["Block, or post as admin"]
  W -->|event| EV["Edit · delete · feature"]
  W -->|review| RV["Hide abusive text with reason"] --> I{Invalid review?}
  I -->|yes| INV["Mark invalid, stops counting"] --> LG["Activity-logged"]
  I -->|no| LG
  D --> LG
  P --> LG
  EV --> LG
  LG --> E([End: moderated])
```

## 7E Delivery Partner management

```mermaid
flowchart TD
  S([Start: Delivery Partners]) --> L["My villages: ratings · cancellations<br/>cash in hand · dues"] --> A{Action needed?}
  A -->|no| E1([End: no change])
  A -->|suspend| SU["Suspend with reason, can't go online"]
  A -->|reactivate| RE["Reactivate with reason"]
  A -->|remove| RM["Permanent removal: Super Admin only"]
  SU --> E2([End: status updated])
  RE --> E2
  RM --> E2
```
