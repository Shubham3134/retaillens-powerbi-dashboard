"""
RetailLens - synthetic retail dataset (India, Jan 2024 - Dec 2025) in a
star schema for the Power BI dashboard. Fixed seed -> reproducible.

Output (../data):
  FactSales_2024.csv, FactSales_2025.csv, DimProduct.csv, DimCustomer.csv, DimStore.csv,
  Returns.csv, SalesTargets.csv
"""
import csv
import os
import random
from datetime import date, timedelta

random.seed(42)
OUT = os.path.join(os.path.dirname(__file__), "..", "data")
os.makedirs(OUT, exist_ok=True)


def wcsv(name, header, rows):
    with open(os.path.join(OUT, name), "w", newline="", encoding="utf-8") as f:
        w = csv.writer(f, lineterminator="\n")
        w.writerow(header)
        w.writerows(rows)


# ---------------- stores ----------------
REGIONS = {
    "North": [("Delhi", "Delhi"), ("Gurugram", "Haryana"), ("Lucknow", "Uttar Pradesh"), ("Jaipur", "Rajasthan"), ("Chandigarh", "Chandigarh")],
    "South": [("Bengaluru", "Karnataka"), ("Chennai", "Tamil Nadu"), ("Hyderabad", "Telangana"), ("Kochi", "Kerala")],
    "West": [("Mumbai", "Maharashtra"), ("Pune", "Maharashtra"), ("Ahmedabad", "Gujarat"), ("Indore", "Madhya Pradesh")],
    "East": [("Kolkata", "West Bengal"), ("Patna", "Bihar"), ("Bhubaneswar", "Odisha"), ("Guwahati", "Assam")],
}
REGION_W = {"North": 1.15, "South": 1.25, "West": 1.10, "East": 0.70}
stores = []
sid = 1
for region, cities in REGIONS.items():
    for city, state in cities:
        for kind in (["Mall", "High Street"] if city in ("Delhi", "Bengaluru", "Mumbai", "Hyderabad", "Chennai", "Kolkata", "Pune") else ["High Street"]):
            stores.append([sid, f"RetailLens {city} {kind}", city, state, region, kind])
            sid += 1
ONLINE_STORE = [sid, "RetailLens Online", "Online", "Online", "Online", "E-commerce"]
stores.append(ONLINE_STORE)
wcsv("DimStore.csv", ["StoreID", "StoreName", "City", "State", "Region", "StoreType"], stores)
physical = [s for s in stores if s[5] != "E-commerce"]

# ---------------- products ----------------
CATALOG = {
    "Electronics": {
        "Mobiles": [("Galaxy M-Series 5G", 15999), ("Redmi Note Pro", 18999), ("iPhone 15", 69999), ("OnePlus Nord", 27999)],
        "Laptops": [("IdeaPad Slim 3", 45999), ("Vivobook 15", 41999), ("MacBook Air M2", 99900), ("Pavilion 14", 62999)],
        "Audio": [("Wireless Earbuds", 1999), ("Bluetooth Speaker", 2999), ("Noise-Cancel Headphones", 8999), ("Soundbar 2.1", 11999)],
        "Accessories": [("Power Bank 20000mAh", 1499), ("USB-C Charger 65W", 1799), ("Smartwatch", 3499), ("Laptop Bag", 1299)],
    },
    "Home Appliances": {
        "Kitchen": [("Mixer Grinder 750W", 3499), ("Air Fryer 4L", 6999), ("Microwave 25L", 11499), ("Induction Cooktop", 2799)],
        "Cooling": [("Ceiling Fan BLDC", 3999), ("Air Cooler 50L", 8999), ("Split AC 1.5T", 38999)],
        "Large Appliances": [("Refrigerator 260L", 26999), ("Washing Machine 7kg", 21999), ("LED TV 43in", 27999)],
    },
    "Furniture": {
        "Office Furniture": [("Ergonomic Chair", 8999), ("Study Table", 6499), ("Bookshelf", 4999)],
        "Home Furniture": [("3-Seater Sofa", 24999), ("Queen Bed", 21999), ("Dining Set 4", 18999), ("Wardrobe 2-Door", 15999)],
    },
    "Clothing": {
        "Men": [("Cotton Shirt", 1299), ("Slim Jeans", 1799), ("Polo T-Shirt", 799), ("Winter Jacket", 2999)],
        "Women": [("Kurta Set", 1999), ("Saree", 2499), ("Western Dress", 1699), ("Leggings Pack", 699)],
        "Kids": [("Kids T-Shirt Pack", 899), ("School Shoes", 1299), ("Kids Jacket", 1499)],
    },
    "Office Supplies": {
        "Stationery": [("Notebook Pack (6)", 349), ("Gel Pen Box", 199), ("Sticky Notes", 149), ("A4 Paper Ream", 399)],
        "Printers & Ink": [("Ink Tank Printer", 12999), ("Ink Bottle Set", 899), ("Laser Toner", 2499)],
    },
}
BRANDS = {"Electronics": ["Samsung", "Xiaomi", "Apple", "OnePlus", "Lenovo", "Asus", "HP", "boAt", "Sony"],
          "Home Appliances": ["Philips", "Bajaj", "LG", "Whirlpool", "Havells", "Voltas"],
          "Furniture": ["Nilkamal", "Godrej Interio", "Wakefit"],
          "Clothing": ["Peter England", "Levi's", "Biba", "W", "Allen Solly", "H&M"],
          "Office Supplies": ["Classmate", "Cello", "Canon", "Epson"]}
# gross margin range by category (cost = price * (1 - margin))
MARGIN = {"Electronics": (0.08, 0.18), "Home Appliances": (0.15, 0.25), "Furniture": (0.25, 0.38),
          "Clothing": (0.35, 0.55), "Office Supplies": (0.20, 0.40)}
# relative demand by category
DEMAND = {"Electronics": 1.0, "Home Appliances": 0.55, "Furniture": 0.30, "Clothing": 1.35, "Office Supplies": 0.9}

products = []
pid = 1
for cat, subs in CATALOG.items():
    for sub, items in subs.items():
        for name, price in items:
            brand = random.choice(BRANDS[cat])
            if name.startswith("iPhone") or name.startswith("MacBook"):
                brand = "Apple"
            margin = random.uniform(*MARGIN[cat])
            cost = round(price * (1 - margin), 0)
            products.append([pid, name, sub, cat, brand, price, cost])
            pid += 1
wcsv("DimProduct.csv", ["ProductID", "ProductName", "SubCategory", "Category", "Brand", "ListPrice", "UnitCost"], products)


def prod_weight(p):
    # cheaper products sell more units; category demand on top
    return DEMAND[p[3]] * (1 / (p[5] ** 0.45))


prod_w = [prod_weight(p) for p in products]

# ---------------- customers ----------------
FIRST = ["Aarav", "Vivaan", "Aditya", "Arjun", "Sai", "Ishaan", "Rohan", "Kabir", "Ananya", "Diya", "Saanvi",
         "Kavya", "Priya", "Neha", "Pooja", "Riya", "Sneha", "Amit", "Rahul", "Vikram", "Meera", "Karan", "Tanvi", "Simran"]
FEMALE = {"Ananya", "Diya", "Saanvi", "Kavya", "Priya", "Neha", "Pooja", "Riya", "Sneha", "Meera", "Tanvi", "Simran"}
LAST = ["Sharma", "Verma", "Singh", "Kumar", "Gupta", "Reddy", "Iyer", "Nair", "Das", "Patel", "Mehta", "Joshi", "Rao", "Banerjee", "Khan", "Yadav"]
customers = []
all_cities = [(c, s, r) for r, cs in REGIONS.items() for c, s in cs]
for cid in range(1, 6001):
    city, state, region = random.choices(all_cities, weights=[REGION_W[x[2]] for x in all_cities])[0]
    fn = random.choice(FIRST)
    age = random.choices(["18-24", "25-34", "35-44", "45-54", "55+"], [0.18, 0.36, 0.24, 0.14, 0.08])[0]
    seg = random.choices(["Consumer", "Corporate", "Small Business"], [0.70, 0.18, 0.12])[0]
    customers.append([cid, f"{fn} {random.choice(LAST)}", "Female" if fn in FEMALE else "Male", age, seg, city, state, region])
wcsv("DimCustomer.csv", ["CustomerID", "CustomerName", "Gender", "AgeGroup", "Segment", "City", "State", "Region"], customers)
cust_by_region = {}
for c in customers:
    cust_by_region.setdefault(c[7], []).append(c)
cust_activity = {c[0]: random.choices([0.3, 1, 3], [0.4, 0.45, 0.15])[0] for c in customers}

# ---------------- sales ----------------
# seasonality: festive Oct-Nov peak, summer peak for cooling, Jan sale
MONTH_W = [1.05, 0.85, 0.90, 0.95, 1.00, 0.95, 0.90, 0.95, 1.05, 1.45, 1.40, 1.15]
SHIP = ["Standard", "Express", "Same Day"]
sales, returns = [], []
order_id = 100001
start = date(2024, 1, 1)
for day in range((date(2025, 12, 31) - start).days + 1):
    d = start + timedelta(days=day)
    growth = 1.0 + 0.16 * (d.year - 2024) + 0.006 * (d.month - 1)      # ~16% YoY growth
    n_orders = int(random.gauss(30, 4) * MONTH_W[d.month - 1] * growth * (1.2 if d.weekday() >= 5 else 1))
    for _ in range(n_orders):
        online = random.random() < (0.34 if d.year == 2024 else 0.41)      # online share rising
        if online:
            store = ONLINE_STORE
            region = random.choices(list(REGIONS), weights=list(REGION_W.values()))[0]
        else:
            store = random.choices(physical, weights=[REGION_W[s[4]] * (1.4 if s[5] == "Mall" else 1) for s in physical])[0]
            region = store[4]
        cl = cust_by_region[region]
        cust = random.choices(cl, weights=[cust_activity[c[0]] for c in cl])[0]
        n_lines = random.choices([1, 2, 3, 4], [0.55, 0.28, 0.12, 0.05])[0]
        ship_mode = random.choices(SHIP, [0.62, 0.30, 0.08])[0] if online else "In-Store"
        ship_days = {"Standard": random.randint(3, 7), "Express": random.randint(1, 3), "Same Day": 0, "In-Store": 0}[ship_mode]
        chosen = set()
        for line in range(1, n_lines + 1):
            for _try in range(5):
                p = random.choices(products, weights=prod_w)[0]
                # seasonal boosts
                if p[2] == "Cooling" and d.month not in (3, 4, 5, 6):
                    if random.random() < 0.7:
                        continue
                if p[0] not in chosen:
                    break
            if p[0] in chosen:
                continue
            chosen.add(p[0])
            qty = random.choices([1, 2, 3, 4, 5], [0.70, 0.17, 0.07, 0.04, 0.02])[0] if p[5] < 5000 else random.choices([1, 2], [0.93, 0.07])[0]
            festive = d.month in (10, 11)
            disc = random.choices([0, 0.05, 0.10, 0.15, 0.20, 0.30], [0.40, 0.18, 0.18, 0.12, 0.08, 0.04 + (0.06 if festive else 0)])[0]
            if cust[4] == "Corporate":
                disc = min(0.35, disc + 0.05)
            unit_price = p[5]
            sales_amt = round(qty * unit_price * (1 - disc), 2)
            cost_amt = round(qty * p[6], 2)
            sales.append([order_id, line, d.isoformat(), (d + timedelta(days=ship_days)).isoformat(), cust[0], p[0],
                          store[0], region, "Online" if online else "Store", ship_mode, qty, unit_price, disc,
                          sales_amt, cost_amt, round(sales_amt - cost_amt, 2)])
            # returns: higher for online clothing and electronics accessories
            rp = 0.025 + (0.05 if online and p[3] == "Clothing" else 0) + (0.02 if p[3] == "Electronics" and online else 0)
            if random.random() < rp:
                reason = random.choices(["Size/Fit Issue", "Damaged in Transit", "Not as Described", "Changed Mind", "Defective"],
                                        [0.45 if p[3] == "Clothing" else 0.02, 0.2, 0.2, 0.25, 0.25 if p[3] in ("Electronics", "Home Appliances") else 0.05])[0]
                returns.append([order_id, line, reason])
        order_id += 1

FACT_HEADER = ["OrderID", "OrderLine", "OrderDate", "ShipDate", "CustomerID", "ProductID", "StoreID", "SalesRegion", "Channel",
               "ShipMode", "Quantity", "UnitPrice", "DiscountPct", "SalesAmount", "CostAmount", "Profit"]
# one file per year, like yearly exports from a POS system (appended in Power Query)
for yr in ("2024", "2025"):
    wcsv(f"FactSales_{yr}.csv", FACT_HEADER, [r for r in sales if r[2].startswith(yr)])
wcsv("Returns.csv", ["OrderID", "OrderLine", "ReturnReason"], returns)

# ---------------- monthly targets by region (2025 only, set ~8% above 2024 actuals x growth plan) ----------------
from collections import defaultdict
act = defaultdict(float)
for r in sales:
    if r[2].startswith("2024"):
        act[(r[7], int(r[2][5:7]))] += r[13]
targets = []
for reg in REGIONS:
    plan = {"North": 1.20, "South": 1.24, "West": 1.18, "East": 1.22}[reg]
    for m in range(1, 13):
        targets.append([f"2025-{m:02d}-01", reg, round(act[(reg, m)] * plan * random.uniform(0.97, 1.03), -3)])
wcsv("SalesTargets.csv", ["MonthStart", "Region", "SalesTarget"], targets)

print(f"stores={len(stores)} products={len(products)} customers={len(customers)} "
      f"orders={order_id - 100001} sales_lines={len(sales)} returns={len(returns)} targets={len(targets)}")
