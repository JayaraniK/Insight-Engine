# Theme codebook (the "answer key" definitions)

| Theme id | Customer problem |
|---|---|
| delivery_monsoon | Deliveries arrive late in the rainy season, so the coffee is stale or damp, and nobody tells the customer |
| grind_confusion | Customers can't tell which grind size suits their filter |
| pause_ux | Pausing or skipping a subscription is hard to find in the app |
| price_increase | Unhappiness with the recent price increase (349 to 429 for 250g) |
| plastic_packaging | Requests for less plastic or recyclable packaging |
| decoction_howto | First-time users don't know how to make decoction |

`has_pii = True` means the text contains a (fake) phone number or email.

## Bonus theme (found during human labelling, round 1)

| Theme id | Customer problem |
|---|---|
| no_proactive_updates | Kaapi Kart changes things or runs late without telling the customer (no delay SMS, pause silently restarting, price rise with no notice). It cuts across delivery, pause and price. |

This theme was not planted on purpose. It emerged when a human labelled the data.
An agent that finds it should get credit, not a penalty.

## Labelling rule learned in round 1

Tag the **root cause**, not the symptom: "coffee tasted stale" is caused by late delivery (`delivery_monsoon`),
and "my coffee tastes weak, ratio?" is caused by not knowing how to brew (`decoction_howto`).
