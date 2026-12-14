# Individual User — workflow

Board: [2. Individual User](https://whimsical.com/DomhcWsjGYdm6C76a9kfgv)

## 2A Buying a deal or product

```mermaid
flowchart TD
  S([Start: Home → Shop]) --> EX["Explore deals in my native village"]
  EX --> J["Join deal / add product to cart"]
  J --> CO["Checkout: choose from the delivery<br/>options enabled on the deal"]
  CO --> ME{Receiving it myself?}
  ME -->|no| REP["Name a representative, another registered user<br/>they get OTP + tracking"]
  ME -->|yes| PAY{Pay online or COD}
  REP --> PAY
  PAY -->|paid / COD| OK["Order confirmed"]
  OK --> O{Delivery option?}
  O -->|self pickup| SP["Collect at deal hub with OTP"]
  O -->|instant| IN["Best online Delivery Partner offered<br/>one at a time, GPS + performance"]
  O -->|route| RT["Joins the Promoter's next route run"]
  IN --> A{Delivery Partner accepted?}
  RT --> A
  A -->|yes| TR["Track live → give OTP at the door"]
  A -->|no one left| N["Native Admin + me notified<br/>offered again today when a partner comes online"]
  N -->|self pickup| SP
  N -->|cancel| CA["Cancel, refund if paid online"] --> E1([End: order cancelled])
  SP --> RA["Rate and review: deal · Promoter · Delivery Partner · Business<br/>reason for a low rating"]
  TR --> RA
  RA --> E2([End: order completed])
```

## 2B Selling (individual seller deal)

```mermaid
flowchart TD
  S([Start: Home → Sell]) --> C["Create deal: items · images · price"]
  C --> H["Pin pickup location on map<br/>default my GPS = deal hub"]
  H --> F["Delivery options: instant · route · self pickup<br/>the Promoter can add or remove them"]
  F --> SUB["Submit, sent in parallel:<br/>nearest Business → participation<br/>nearest Promoter → review"]
  SUB --> B{Business accepted?}
  B -->|none left| DR["Back to draft<br/>me + Native Admin notified"] --> E1([End: deal stays in draft])
  B -->|yes| MV["Hub moves to the Business<br/>I drop stock there"]
  MV --> P{Promoter approved?}
  P -->|none left| DR
  P -->|yes| PUB["Promoter publishes globally"]
  PUB --> SO["Seller orders · earnings · payouts · COD dues"]
  SO --> E2([End: deal live and selling])
```

## 2C Posting (audience)

```mermaid
flowchart TD
  S([Start: Home → Feed]) --> C["Create post: text · photos"]
  C --> A{Choose audience}
  A -->|public| PU["Visible to all native villages"]
  A -->|private| PR["Visible only in my own native village"]
  PU --> P["Post published"]
  PR --> P
  P --> O["Others like · comment · share · save · follow me"]
  O --> E([End: post live in feed])
```

## 2D Booking a business service

```mermaid
flowchart TD
  S([Start: Home → Book a service]) --> B["Browse business packages"]
  B --> P["Book package → pay"]
  P --> C{Business confirms?}
  C -->|yes| D["Service delivered, Business marks complete"]
  C -->|no / I cancel| X["Refund per cancellation policy, admin processes"] --> E1([End: booking refunded])
  D --> R["Rate the business"] --> E2([End: booking completed])
```
