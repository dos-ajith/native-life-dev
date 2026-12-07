# Club / Community — workflow

Board: [6. Club / Community](https://whimsical.com/E2BRE3scPBAbkiy9A9EgXq)

No v1 changes, so there are no tasks.

## 6A Creating a community

```mermaid
flowchart TD
  S([Start: Club / Community role approved]) --> C["Create community: name · image · public / private"]
  C -->|submit| R{Native Admin review}
  R -->|reject| J["Edit and resubmit<br/>blocked after too many rejections"] -->|resubmit| C
  R -->|approve| L["Community LIVE"] --> E([End: open to members])
```

## 6B Members and moderation

```mermaid
flowchart TD
  S([Start: user wants to join]) --> T{Public or private?}
  T -->|public| J["Joins straight away"]
  T -->|private| Q["Join request"] --> A{Owner approves?}
  A -->|no| E1([End: not a member])
  A -->|yes| M["Member: chat · polls · timeline"]
  J --> M
  M --> O["Owner moderates: remove post with reason, block members"]
  O --> E2([End: active member])
```
