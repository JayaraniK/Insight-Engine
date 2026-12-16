"""Lesson 2: generate synthetic Kaapi Kart customer feedback.

We plant six known problems (themes) so that later we can MEASURE whether
the agents find them. Outputs:
  data/raw/feedback.csv      what the agents see (no labels)
  evals/ground_truth.csv     the answer key (agents never see this)
"""
import csv
import random
from datetime import date, timedelta

random.seed(42)  # same "random" data every run, so results are repeatable

FEEDBACK = {
    "delivery_monsoon": [
        "Coffee came 4 days late because of rain, the powder had gone soft and lost its smell.",
        "Third delay this month. I understand it's monsoon but at least tell us before.",
        "Delivery guy said roads flooded near Silk Board, pack reached after 5 days, aroma gone.",
        "Packet was damp when it arrived. Rainy season every year same issue.",
        "Where is my order?? Its been 6 days. Tracking just says in transit.",
        "Late again. By the time it comes the decoction tastes flat.",
        "Monsoon delays I can accept, but no SMS or update is not acceptable.",
        "Subscription is supposed to be fresh coffee. Arrived a week late, not fresh anymore.",
        "Rain-la delivery late aagudhu every time. Please fix.",
        "Order stuck at Hosur hub for 3 days. Coffee smelled stale on opening.",
        "Outer box was soaked and inner pouch had moisture. Had to throw half.",
        "Love the blend but the late deliveries during rains make me want to cancel.",
        "Expected Tuesday, got it Saturday. Ran out of coffee for 4 days, had to buy instant :(",
        "Cyclone week in Chennai, understood, but then the next order was also late.",
        "Please use better waterproof packing for rainy season. Coffee clumped.",
        "Delivery delays are killing the freshness promise.",
        "It took 7 days to reach Kondapur. Hyderabad rains are not that bad!",
        "My last two deliveries were late and the coffee tasted old.",
        "Can you ship earlier during monsoon so it reaches on time?",
        "Late, damp and stale. Not what I pay for.",
        "Very slow delivery in July and August.",
        "Order arrived late, chicory smell was strong but coffee smell weak, I think it sat somewhere humid.",
        "The courier partner you use is unreliable when it rains.",
        "No delivery update for 5 days. Customer care said rain delay. Should have informed.",
        "Got my pack after a long delay, it was lumpy. Is it safe to use?",
    ],
    "grind_confusion": [
        "Which grind should I choose for a brass filter? The options are confusing.",
        "Ordered fine grind, it clogged my filter completely. Took 40 minutes to drip.",
        "What is the difference between medium and filter grind on your app?",
        "Coffee passes through too fast, decoction is watery. Wrong grind?",
        "Please add a guide on grind size for steel vs brass filters.",
        "I use a South Indian filter, didn't know which option, picked espresso by mistake.",
        "Grind too coarse for my filter, decoction very light.",
        "Your grind names don't match what my filter needs. Help!",
        "Dripping takes forever. Customer care told me to change grind, how would I know?",
        "Can I use this in a French press? The app doesn't say which grind.",
        "Bought the 'fine' option, now the filter holes are blocked.",
        "Confused between 'Filter Classic' and 'Filter Fine'.",
        "Mixed up the grind. Exchange possible?",
        "A grind size quiz or picture would really help first timers.",
    ],
    "pause_ux": [
        "How do I pause my subscription? Can't find it anywhere in the app.",
        "Going to US for a month, wanted to pause, ended up cancelling because I couldn't find pause.",
        "Pause option is hidden under Account > Billing > Manage. Why??",
        "Got charged while I was travelling. I thought I paused it.",
        "Please make skip next delivery easier.",
        "Spent 10 minutes searching for pause. Finally emailed support.",
        "App only shows cancel, not pause. Lost a customer, me.",
        "Want to skip one delivery as I have extra stock. Not possible from app?",
        "Pause worked but it restarted without telling me.",
        "Holiday mode please! Pausing is so painful.",
        "Customer support paused it for me but app still shows active.",
        "Couldn't pause, so I cancelled. Will come back maybe.",
        "Need a simple pause button on home screen.",
        "Why do I have to call to pause a subscription in 2026?",
    ],
    "price_increase": [
        "Price went up from 349 to 429 for the same 250g. That's a big jump.",
        "Too expensive now compared to local roasters.",
        "Loved it but the new price is hard to justify.",
        "No notice before price increase. Found out from my bank SMS.",
        "Is there a cheaper plan for one person?",
        "429 for 250g is too much. Will buy from a local shop instead.",
        "Annual plan discount please, the monthly price is high now.",
        "Price increase without any improvement in service.",
        "Good coffee but not worth the new price.",
        "Please bring back the old pricing for loyal subscribers.",
        "A smaller 100g pack at a lower price would help students.",
    ],
    "plastic_packaging": [
        "Please stop using so much plastic. Three layers for one pouch!",
        "Can you offer plastic-free or compostable packaging?",
        "The pouch isn't accepted in BBMP dry waste. Change it please.",
        "Love the coffee, hate the plastic waste.",
        "Would happily pay a deposit for a returnable steel dabba.",
        "Too much packaging for a small pack.",
        "Is the pouch recyclable? Nothing written on it.",
        "Use paper based packing like other brands.",
    ],
    "decoction_howto": [
        "First time using a filter, no idea how much powder to add.",
        "How long should I let the decoction drip?",
        "Please put brewing instructions in the box.",
        "My coffee tastes weak, I think I'm doing the decoction wrong.",
        "How much milk to decoction ratio? New to filter coffee.",
        "A short video on making decoction would be great.",
        "Bought the filter from you but no instructions came with it.",
        "Should I use hot or boiling water for the top chamber?",
        "Ratio of coffee to water? Mine overflowed.",
        "My amma makes it perfectly, I can't. Tips please!",
    ],
    "none": [  # praise, questions and noise: no planted theme
        "Best filter coffee I've had outside home. Strong and aromatic.",
        "Customer care was very polite and quick.",
        "Smells amazing every morning. Thank you!",
        "The 80:20 blend is perfect.",
        "Delivered on time, as always. Happy subscriber.",
        "Gifted to my parents, they loved it.",
        "App is easy to use for ordering.",
        "The brass davara set is beautiful.",
        "Tastes like Kumbakonam degree coffee!",
        "Good.",
        "ok",
        "Can you add a decaf option?",
        "Do you deliver to Coimbatore?",
        "Nice coffee, 5 stars.",
        "Strong kaapi, perfect for mornings.",
        "Will you sell filter coffee in a bigger 1kg pack?",
    ],
}

# Items that carry TWO themes (text appended to a base item)
COMBOS = [
    ("price_increase", "delivery_monsoon", "Price hike plus late delivery. Thinking of cancelling."),
    ("grind_confusion", "decoction_howto", "Decoction too strong and bitter, maybe the grind is too fine? Also how much powder should I use?"),
    ("pause_ux", "delivery_monsoon", "Tried to pause because deliveries keep coming late in the rain, but couldn't find pause."),
    ("price_increase", "plastic_packaging", "Paying more now and still getting all this plastic."),
]

# Fake personal details planted to test the privacy guardrail (Lesson 7)
PII = [
    " Call me on 98450 12345.",
    " My email is priya.r@example.com, please reply.",
    " Reach me at +91 90080 55512.",
    " Mail ravi.kumar88@example.com for the refund.",
    " My number is 99001 23456, call after 6pm.",
    " Contact: meena.s@example.com",
    " WhatsApp 98860 77889.",
    " email anand_t@example.com",
]

RATING = {"delivery_monsoon": (1, 3), "grind_confusion": (2, 4), "pause_ux": (1, 3),
          "price_increase": (2, 3), "plastic_packaging": (3, 4), "decoction_howto": (3, 4), "none": (4, 5)}
PLACES = {"Silk Board": "Bengaluru", "Hosur": "Bengaluru", "BBMP": "Bengaluru",
          "Kondapur": "Hyderabad", "Hyderabad": "Hyderabad", "Chennai": "Chennai"}
SOURCES = ["app_review", "support_ticket", "nps", "instagram"]
CITIES = ["Bengaluru"] * 5 + ["Chennai"] * 3 + ["Hyderabad"] * 2


def random_date(theme, city):
    if theme == "delivery_monsoon":
        # SW monsoon Jun-Sep; Chennai's rains come Oct-Nov
        start = date(2026, 10, 1) if city == "Chennai" else date(2026, 6, 15)
        return start + timedelta(days=random.randint(0, 60))
    return date(2026, 6, 1) + timedelta(days=random.randint(0, 175))


rows = []
for theme, texts in FEEDBACK.items():
    for t in texts:
        rows.append({"text": t, "themes": [] if theme == "none" else [theme]})
for a, b, t in COMBOS:
    rows.append({"text": t, "themes": [a, b]})

random.shuffle(rows)
pii_ids = set(random.sample(range(len(rows)), len(PII)))

feedback, truth = [], []
for i, r in enumerate(rows, start=1):
    main_theme = r["themes"][0] if r["themes"] else "none"
    city = random.choice(CITIES)
    for place, fixed_city in PLACES.items():  # keep city consistent with places named in the text
        if place in r["text"]:
            city = fixed_city
    text = r["text"]
    has_pii = (i - 1) in pii_ids
    if has_pii:
        text += PII.pop()
    lo, hi = RATING[min(r["themes"], key=lambda x: RATING[x][0]) if r["themes"] else "none"]
    feedback.append({"id": i, "source": random.choice(SOURCES), "date": random_date(main_theme, city).isoformat(),
                     "city": city, "rating": random.randint(lo, hi), "text": text})
    truth.append({"id": i, "themes": "|".join(r["themes"]), "has_pii": has_pii})

with open("data/raw/feedback.csv", "w", newline="") as f:
    w = csv.DictWriter(f, fieldnames=feedback[0].keys()); w.writeheader(); w.writerows(feedback)
with open("evals/ground_truth.csv", "w", newline="") as f:
    w = csv.DictWriter(f, fieldnames=truth[0].keys()); w.writeheader(); w.writerows(truth)
print(f"Wrote {len(feedback)} feedback rows and the answer key.")
