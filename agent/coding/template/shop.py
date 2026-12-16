from calc import fmt_price

ITEMS = [{"name": "mug", "cents": 1200, "stock": 3}, {"name": "cap", "cents": 2500, "stock": 0},
         {"name": "tee", "cents": 1800, "stock": 12}]

def label(item):
    return f"{item['name']}: {fmt_price(item['cents'])}"
