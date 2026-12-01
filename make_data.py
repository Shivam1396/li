"""Creates the three small raw source files (with deliberate data problems to catch)."""
import csv, json, random
random.seed(7)
PRODUCTS = {"Laptop": 55000, "Monitor": 12000, "Keyboard": 1500, "Mouse": 800, "Headset": 3200}
REGIONS = ["North", "South", "East", "West"]

def row(oid, month, channel):
    p = random.choice(list(PRODUCTS))
    return {"order_id": f"ORD-{oid:04d}", "order_date": f"2026-{month:02d}-{random.randint(1,28):02d}",
            "region": random.choice(REGIONS), "product": p, "quantity": random.randint(1, 5),
            "unit_price": PRODUCTS[p], "channel": channel}

def make(start, n, month, channel):
    return [row(start + i, month, channel) for i in range(n)]

online, store, partner = make(1, 40, 10, "online"), make(41, 40, 10, "store"), make(81, 30, 11, "partner")
# --- inject problems ---
online[3]["region"] = ""                     # missing
online[9]["unit_price"] = ""                 # missing
online[15]["quantity"] = -2                  # invalid
store[5]["order_date"] = "31/31/2026"        # invalid date
store[11]["region"] = "Mars"                 # invalid region
store[20]["unit_price"] = 0                  # invalid
store.append(dict(store[0]))                 # duplicate inside file
partner[2]["order_id"] = online[1]["order_id"]   # duplicate across files
partner[7]["quantity"] = ""                  # missing

for name, data in (("sales_online.csv", online), ("sales_store.csv", store)):
    with open(f"data/raw/{name}", "w", newline="") as f:
        w = csv.DictWriter(f, fieldnames=list(data[0])); w.writeheader(); w.writerows(data)
# saved/mock response standing in for an online API
json.dump({"source": "partner_api_mock", "fetched_at": "2026-11-30T09:00:00", "orders": partner},
          open("data/raw/partner_api_response.json", "w"), indent=2)
print("raw files created")
