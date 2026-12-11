 # A list of strings
cities = ["Bengaluru", "Chennai", "Hyderabad"]
print(cities[0])            # Python counts from 0, so this is the first item
print(len(cities))          # len = how many items

# A dictionary: one piece of customer feedback
review = {
	"id": 1,
	"source": "app_store",
	"rating": 2,
	"text": "Coffee arrived 4 days late in the rain, tasted stale",
}
print(review["text"])

# A list of dictionaries: this is what your agent's data looks like
reviews = [
	review,
	{"id": 2, "source": "nps", "rating": 5, "text": "Best filter coffee outside my amma's kitchen"},
]

# Loop: do something for each item
for r in reviews:
	print(f"#{r['id']} ({r['rating']}★): {r['text']}")
