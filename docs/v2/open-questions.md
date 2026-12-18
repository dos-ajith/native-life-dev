# v2 decisions and open questions

## Decided

Confirmed for the [updated board](https://whimsical.com/QnMRd9JWaQJxUyUfAEPGNi), recorded 2026-12-17.

| Topic | Decision |
|---|---|
| Unverified seller | Cannot create a deal until the verification is approved. |
| Who reviews verification | Anyone holding the review permission, assigned through roles and permissions. Super Admin has it by default; it can be given to a Native Admin. |
| Verification result | Approved, or needs a change: the seller fixes it and resends. |
| Farm fresh | Optional; needed only for pre-booking on a bulk deal. |
| Verification documents | An admin manages one list for seller verification and one for farm fresh, like the role documents. Only the farm location is always needed; farm photos are asked for only if the admin adds them to the list. |
| Changed document list | Applies to sellers who send or resend afterwards; approved sellers stay approved. |
| Who delivers | One of: deal creator, stock at the Business (current system), Delivery Partner directly. |
| Delivery options per deliverer | Deal creator: instant, group. Stock at the Business: instant, self pickup, route request. Delivery Partner directly: none, it starts after the deal ends. |
| Route delivery | The seller asks for it; the Promoter confirms it and assigns the route. |
| Publishing, stock at the Business | Automatic once both the Business and the Promoter accept. |
| Publishing, creator or Delivery Partner | Straight away; held for a Super Admin only when the seller has negative ratings or reviews. |
| First deal | The seller history check is skipped. |
| Creator delivery | Instant or group. Group starts when the deal ends or the minimum joiners are reached. |
| Direct Delivery Partner | Starts after the deal ends. |
| OTP | Every pickup by a partner and every delivery to a buyer uses one. |
| Rating | The buyer rates the seller and the Delivery Partner. |

## v1 decisions replaced

| v1 | Replaced by |
|---|---|
| [Q8](../v1/open-questions.md): no seller transport | The deal creator can deliver. |
| Q20: the Promoter publishes with a separate call | Automatic once both accept. |
| Q22: the Promoter switches route on or off during review | The Promoter confirms the seller's request. |
| Q24: every deal needs a participating Business | Only when the stock goes to a Business. |

v1 decisions not listed here still apply.

## Open questions

Each has a recommendation. Record the answer, with its date, in the Decision column.

| ID | Question | Why it matters | Recommendation | Blocks | Decision |
|---|---|---|---|---|---|
| V2-Q1 | Who needs seller verification: everyone, or only people not already verified in another way? | Promoters and verified businesses already passed a document review | Individual sellers only; an approved Promoter, or a deal for a verified business, counts as verified. A bank account is needed in every case | V2-DC-1 | 2026-12-17: Individual sellers only. An approved Promoter, or a deal for a verified business, counts as verified. Every seller needs a payout account. |
| V2-Q2 | Which documents, and what must be unique to the request? The design asks for a business name, map location, address and any proof, without GST or PAN | Decides the fields and the table | Follow the design; link the existing payout account instead of storing bank details again | V2-DC-1 | 2026-12-17: Follow the design: business name, map location, address and at least one proof document. The payout account is linked; bank or UPI is accepted. |
| V2-Q3 | What does a seller submit for farm fresh? | Nothing defines it yet | Farm location, photos of the farm and one proof document | V2-DC-2 | 2026-12-17: Farm location and the documents on the admin's list. The fixed farm photo was dropped the same day. |
| V2-Q4 | What happens to sellers who already have deals? | They would be locked out on release day | Published deals and orders carry on; existing drafts stay editable, but a new deal or a submit needs verification | V2-DC-3 | 2026-12-17: Published deals, deals in review and their orders carry on. Existing drafts stay editable, but a new deal or a submit needs verification, also after a deal returns to draft. |
| V2-Q5 | Is the deal type a new field or the existing Deal / Bulk Deal category? | Two sources of the same fact can disagree | A new field, and stop using the category for it | V2-DC-4 | 2026-12-17: A new `deal_type` field. `category_id` is optional; an older app that sends only the category gets the type from it. The category is set from the type and stays in responses for now. |
| V2-Q6 | Pre-booking is chosen without farm fresh verification. What next? | The board stops there | Let the seller continue without pre-booking or go and verify | V2-DC-5 | 2026-12-17: The seller completes farm fresh verification first, or turns pre-booking off. Nothing with pre-booking is saved until the farm is approved. |
| V2-Q7 | What does pre-booking let a buyer do: order before the start date, or before the stock exists, and when do they pay? | It decides the order and payment rules | Order before the deal starts, paid as a normal order, delivered after it starts | V2-DC-5 | 2026-12-17: Buyers order before the start date and pay as for a normal order. The seller confirms the order, and delivery or pickup begins, once the deal starts. |
| V2-Q8 | Who is "the seller" on a business deal? | Businesses are already rated | The deal creator for individual deals; the Business rating for business deals | V2-BU-1 | 2026-12-17: The deal creator for individual deals, with a new Seller rating. Business deals keep only the Business rating. |
| V2-Q9 | What counts as negative ratings or reviews? | It decides who is held | Average below 3 over the last 90 days, ignoring ratings marked invalid; no ratings is not negative | V2-DC-7 | 2026-12-17: Average below 3 over the last 90 days, ignoring ratings marked invalid. No ratings is not negative, and there is no minimum number of ratings. Seller ratings count for individual deals, Business ratings for business deals. |
| V2-Q10 | Can the admin reject a held deal, and then what? Does the hold also apply to stock at the Business? | The board shows only "review and publish" | Reject with a reason, back to draft, seller notified. No hold for stock at the Business: the Promoter and Business judge it | V2-SA-2 | 2026-12-18: The admin publishes, or rejects with a reason: the deal returns to the seller's drafts and the seller is notified with the reason; submitting again holds it again while the ratings are still low. No hold for stock at the Business. |
| V2-Q11 | When does the Promoter confirm the route, now that the deal goes live on acceptance? | The current switch works only in review | When accepting or any time while the deal is live; route stays hidden until then | V2-PR-2 | |
| V2-Q12 | Who sets the creator's delivery fee, and how far do they deliver? | Nothing defines it | The creator sets a flat fee, which may be 0, and a maximum distance on the deal | V2-DC-9, V2-SA-3 | |
| V2-Q13 | What if the minimum joiners are never reached by the end? | The board starts group delivery at the end either way | Deliver anyway | V2-DC-10 | |
| V2-Q14 | How is the direct partner chosen: at random, or ranked like instant? What if nobody accepts? | Random ignores distance, rating and cancellations | Use the existing ranked, one-at-a-time search; if nobody accepts, escalate to the admin and let the creator deliver | V2-DP-1 | |
| V2-Q15 | How is the direct partner paid, what does the buyer pay for delivery, and who earns when there is no Promoter? | One trip carries many orders, and no Promoter or Business takes part | Pay by km over all stops; each buyer pays the instant fee for their distance; no Promoter or participation share | V2-SA-3 | |
| V2-Q16 | Can buyers still rate the deal, Promoter and Business? | v1 ranking uses those ratings | Yes, keep them; show the seller and partner first | V2-BU-3 | |
