from generate_data import build_dataset
data = build_dataset()

orders = data["orders"]
stores = data["dark_stores"]
clusters = data["clusters"]
cats = data["categories"]

# ---------- Task 1: day parts ----------
def day_part(hour):
    if hour <= 10:
        return "Morning"
    elif hour <= 15:
        return "Afternoon"
    elif hour <= 20:
        return "Evening"
    else:
        return "Late night"

print("=== Task 1: day parts ===")
for h in [6, 10, 11, 15, 16, 20, 21, 23]:
    print(h, day_part(h))
mismatch = 0
for o in orders:
    if o["day_part"] != day_part(o["order_hour"]):
        mismatch += 1
print("Orders with stored day_part different from day_part(order_hour):", mismatch)

# ---------- Task 2: look-ups ----------
print("\n=== Task 2: look-ups ===")
cluster_name_of = {}
cluster_city_of = {}
for c in clusters:
    cluster_name_of[c["cluster_id"]] = c["cluster_name"]
    cluster_city_of[c["cluster_id"]] = c["city"]

store_info = {}
for s in stores:
    store_info[s["store_id"]] = (s["store_name"],
                                 cluster_name_of[s["cluster_id"]],
                                 cluster_city_of[s["cluster_id"]])
category_name = {}
for c in cats:
    category_name[c["category_id"]] = c["category_name"]

stores_with_orders = set()
for o in orders:
    stores_with_orders.add(o["store_id"])
for sid in store_info:
    if sid not in stores_with_orders:
        print("Store with no orders:", sid, store_info[sid])
print("Total orders loaded:", len(orders))

# attach cluster, city and category name to each order (new keys, data unchanged)
for o in orders:
    o["cluster"] = store_info[o["store_id"]][1]
    o["city"] = store_info[o["store_id"]][2]
    o["category"] = category_name[o["category_id"]]

# ---------- Task 3: statistics function ----------
def segment_stats(rows):
    n = len(rows)
    if n == 0:
        return (0, 0.0, 0.0, 0.0, None)
    compliant = 0
    total = 0
    counts = {}
    for r in rows:
        d = r["delivery_minutes"]
        total += d
        if d <= 10:
            compliant += 1
        counts[d] = counts.get(d, 0) + 1
    compliance = 100.0 * compliant / n
    mean = total / n
    sq = 0.0
    for r in rows:
        sq += (r["delivery_minutes"] - mean) ** 2
    std = (sq / n) ** 0.5
    mode = None
    best = 0
    for value in sorted(counts):          # ascending, so ties keep the smallest
        if counts[value] > best:
            best = counts[value]
            mode = value
    return (n, compliance, mean, std, mode)

def show(t):
    return (t[0], round(t[1], 1), round(t[2], 2), round(t[3], 2), t[4])

print("\n=== Task 3: statistics for all orders ===")
print("(n, compliance_pct, mean_delivery, std_dev, mode) =", show(segment_stats(orders)))
disagree = 0
for o in orders:
    flag = 1 if o["delivery_minutes"] <= 10 else 0
    if flag != o["within_10_min"]:
        disagree += 1
print("Orders where computed flag disagrees with within_10_min:", disagree)

# ---------- Task 4: segment tables ----------
def group_by(rows, key):
    g = {}
    for r in rows:
        k = key(r)
        if k not in g:
            g[k] = []
        g[k].append(r)
    return g

def print_table(title, groups):
    print("\n--- " + title + " ---")
    print("{:<32}{:>8}{:>12}{:>10}{:>10}{:>6}".format(
        "segment", "orders", "compliance", "mean", "std", "mode"))
    for k in sorted(groups):
        n, comp, mean, std, mode = segment_stats(groups[k])
        print("{:<32}{:>8}{:>12.1f}{:>10.2f}{:>10.2f}{:>6}".format(
            str(k), n, comp, mean, std, mode))

print("\n=== Task 4: segment tables ===")
by_hour = group_by(orders, lambda r: r["order_hour"])
by_cluster = group_by(orders, lambda r: r["cluster"])
by_category = group_by(orders, lambda r: r["category"])
by_daypart = group_by(orders, lambda r: r["day_part"])
print_table("By order_hour", by_hour)
print_table("By cluster", by_cluster)
print_table("By category", by_category)
print_table("By day part", by_daypart)

low_h = None
high_h = None
for h in sorted(by_hour):
    st = segment_stats(by_hour[h])
    if st[0] >= 100:
        if low_h is None or st[1] < low_h[1]:
            low_h = (h, st[1])
        if high_h is None or st[1] > high_h[1]:
            high_h = (h, st[1])
print("\nHour with lowest compliance (>=100 orders): {} ({:.1f}%)".format(low_h[0], low_h[1]))
print("Hour with highest compliance (>=100 orders): {} ({:.1f}%)".format(high_h[0], high_h[1]))

# ---------- Task 5: cells and the three bottleneck patterns ----------
print("\n=== Task 5: cells ===")
cells = group_by(orders, lambda r: (r["cluster"], r["day_part"]))
print("{:<32}{:<12}{:>8}{:>12}{:>10}{:>10}{:>6}".format(
    "cluster", "day_part", "orders", "compliance", "mean", "std", "mode"))
for k in sorted(cells):
    n, comp, mean, std, mode = segment_stats(cells[k])
    print("{:<32}{:<12}{:>8}{:>12.1f}{:>10.2f}{:>10.2f}{:>6}".format(
        k[0], k[1], n, comp, mean, std, mode))

qualifying = []
non_qualifying = []
for k in cells:
    st = segment_stats(cells[k])
    if st[0] >= 100:
        qualifying.append((k, st[0], st[1]))
    else:
        non_qualifying.append((k, st[0], st[1]))
print("\nQualifying cells (>=100 orders):", len(qualifying))

remaining = list(qualifying)
top3 = []
for _ in range(3):
    worst = remaining[0]
    for item in remaining:
        if item[2] < worst[2]:
            worst = item
    top3.append(worst)
    remaining.remove(worst)

print("\nThree bottleneck patterns (rank order):")
for i in range(3):
    k, n, comp = top3[i]
    late = 0
    for r in cells[k]:
        if r["delivery_minutes"] > 10:
            late += 1
    print("{}. {} | {} | orders={} | compliance={:.1f}% | late orders={}".format(
        i + 1, k[0], k[1], n, comp, late))

lowest_nq = non_qualifying[0]
for item in non_qualifying:
    if item[2] < lowest_nq[2]:
        lowest_nq = item
print("\nLowest-compliance NON-qualifying cell: {} | {} | orders={} | compliance={:.1f}%".format(
    lowest_nq[0][0], lowest_nq[0][1], lowest_nq[1], lowest_nq[2]))

# ---------- Task 7: stage and category ----------
def mean_of(rows, field):
    total = 0
    for r in rows:
        total += r[field]
    return total / len(rows)

print("\n=== Task 7: which stage, which category ===")
all_pick = mean_of(orders, "pick_minutes")
all_ride = mean_of(orders, "ride_minutes")
print("All orders: mean pick = {:.2f}, mean ride = {:.2f}".format(all_pick, all_ride))

for i in range(3):
    k = top3[i][0]
    rows = cells[k]
    cell_comp = segment_stats(rows)[1]
    mp = mean_of(rows, "pick_minutes")
    mr = mean_of(rows, "ride_minutes")
    pick_ex = mp - all_pick
    ride_ex = mr - all_ride
    if pick_ex >= 0.5 and pick_ex > ride_ex:
        stage = "picking"
    elif ride_ex >= 0.5 and ride_ex > pick_ex:
        stage = "riding"
    else:
        stage = "neither"
    print("\nPattern {}: {} | {}".format(i + 1, k[0], k[1]))
    print("  mean pick {:.2f} (excess {:.2f}), mean ride {:.2f} (excess {:.2f}) -> stage: {}".format(
        mp, pick_ex, mr, ride_ex, stage))
    by_cat = group_by(rows, lambda r: r["category"])
    driven = False
    driver = None
    for cname in sorted(by_cat):
        st = segment_stats(by_cat[cname])
        if st[0] >= 20:
            gap = cell_comp - st[1]
            print("  {:<24} orders={:>4}  compliance={:>5.1f}%  gap={:>6.1f}".format(
                cname, st[0], st[1], gap))
            if gap >= 20:
                driven = True
                driver = cname
    print("  category-driven:", "yes" if driven else "no")
    if driven:
        in_cat = []
        others = []
        for r in rows:
            if r["category"] == driver:
                in_cat.append(r)
            else:
                others.append(r)
        print("  {} mean pick = {:.2f} vs other orders in cell = {:.2f}".format(
            driver, mean_of(in_cat, "pick_minutes"), mean_of(others, "pick_minutes")))

# ---------- Task 8: is the decline only these three cells? ----------
print("\n=== Task 8: weeks 1-2 vs weeks 7-8 ===")
top3_keys = set()
for item in top3:
    top3_keys.add(item[0])

for city in ["Mumbai", "Bengaluru"]:
    city_rows = [r for r in orders if r["city"] == city]
    outside = [r for r in city_rows if (r["cluster"], r["day_part"]) not in top3_keys]
    for label, rows in [("all orders", city_rows), ("outside the three patterns", outside)]:
        early = [r for r in rows if r["order_week"] <= 2]
        late_w = [r for r in rows if r["order_week"] >= 7]
        e = segment_stats(early)
        l = segment_stats(late_w)
        print("{} | {}: weeks1-2 orders={} compliance={:.1f}% | weeks7-8 orders={} compliance={:.1f}% | fall={:.1f}".format(
            city, label, e[0], e[1], l[0], l[1], e[1] - l[1]))