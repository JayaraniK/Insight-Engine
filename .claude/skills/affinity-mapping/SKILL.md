---
name: affinity-mapping
description: Cluster raw customer feedback into evidence-backed themes. Use whenever asked to find patterns, themes, pain points or insights in customer feedback, reviews, tickets or survey comments.
---

# Affinity mapping (Kaapi Kart research method)

Follow these steps in order.

## 1. Read everything first
- Call `feedback_stats` to see the size and shape of the data.
- The dataset is small, so fetch ALL items (search with an empty keyword and a high limit)
  instead of relying on keyword searches, which miss items that use different words.
- Do not start with preset categories. Let the groups come from the data.

## 2. Group by root cause, not symptom
- "Coffee tasted stale" is a symptom. If it arrived late, the root cause is late delivery.
- "My coffee is weak" is a symptom. If they don't know the brewing ratio, the root cause is missing brewing guidance.
- An item can belong to more than one theme.
- Praise and neutral questions are not themes. Count them separately.

## 3. Name each theme as a customer problem
- Write it in the customer's voice: "I can't find how to pause my subscription",
  not a feature name like "Pause button".

## 4. Back every theme with evidence
- At least 3 items per theme. If fewer, list it under "weak signals" instead.
- Quote customers word for word and add the id, like "Late, damp and stale." (#68).
- Never paraphrase inside quotation marks.

## 5. Look across themes
- Note patterns that cut across several themes, e.g. the company not telling customers
  about changes, or one problem making another worse (late delivery leads to pause attempts).

## 6. Report numbers honestly
- For each theme: how many items, and the share of all items (e.g. 27 of 102, 26%).
- Say how confident you are (high / medium / low) and why.
