# Regional SLA Dashboard Specification (Tableau)

## Data setup

Source: `orders_clean.csv`. Data source filter: `status = delivered`.

| Calculated field | Formula |
|---|---|
| On Time | `IF [delivery_minutes] <= 10 THEN 1 ELSE 0 END` |
| Compliance | `AVG([On Time])` |
| Week | `INT(DATEDIFF('day', #2026-11-02#, [order_ts]) / 7) + 1` |
| Day Part | `IF DATEPART('hour',[order_ts]) <= 10 THEN 'Morning' ELSEIF DATEPART('hour',[order_ts]) <= 14 THEN 'Midday' ELSEIF DATEPART('hour',[order_ts]) <= 18 THEN 'Afternoon' ELSEIF DATEPART('hour',[order_ts]) <= 21 THEN 'Evening' ELSE 'Night' END` |
| Target Status | `IF [Compliance] >= 0.9 THEN 'At or above 90%' ELSE 'Below 90%' END` |
| Excess Late | `SUM(1 - [On Time]) - COUNT([order_id]) * MIN({FIXED : AVG(1 - [On Time])})` |

## C1. Five worksheets

| Worksheet | Question answered | Chart type | Columns | Rows | Marks (colour) | Filters |
|---|---|---|---|---|---|---|
| 1. Compliance | Are we at the 90% target? | Big number with target text | none | none | Text, coloured by Target Status | City |
| 2. By week | Is compliance falling? | Line with 90% reference line | Week | Compliance | Line, single blue | City |
| 3. By day-part | When do we miss? | Bar with 90% reference line | Day Part (manual time order) | Compliance | Bar, single blue | City |
| 4. By cluster | Which clusters drive late orders? | Sorted horizontal bar, 90% line | Compliance | Cluster | Green at or above 90%, red below | City, Top N |
| 5. By category | Which products miss most? | Sorted horizontal bar, 90% line | Compliance | Category | Bar, single blue | City |

### Values shown (compliance %)

**1. Big number:** All 84.26, Mumbai 83.60, Bengaluru 84.92.

**2. Week**

| City | W1 | W2 | W3 | W4 |
|---|---|---|---|---|
| All | 86.51 | 85.52 | 83.73 | 81.26 |
| Mumbai | 86.18 | 84.82 | 82.79 | 80.68 |
| Bengaluru | 86.83 | 86.24 | 84.66 | 81.86 |

**3. Day-part**

| City | Morning | Midday | Afternoon | Evening | Night |
|---|---|---|---|---|---|
| All | 92.19 | 92.62 | 92.83 | 70.26 | 92.89 |
| Mumbai | 91.97 | 93.00 | 92.65 | 68.54 | 93.12 |
| Bengaluru | 92.41 | 92.23 | 93.01 | 72.01 | 92.66 |

**4. Cluster** (ordered by excess late orders)

| Cluster | City | Compliance | Excess late | Colour |
|---|---|---|---|---|
| Whitefield | Bengaluru | 74.46 | 242.9 | red |
| Lower Parel | Mumbai | 83.43 | 21.0 | red |
| Andheri West | Mumbai | 83.62 | 15.7 | red |
| Powai | Mumbai | 83.66 | 14.7 | red |
| Bandra | Mumbai | 83.72 | 13.4 | red |
| Koramangala | Bengaluru | 88.31 | -100.4 | red |
| Indiranagar | Bengaluru | 88.50 | -101.7 | red |
| HSR Layout | Bengaluru | 88.53 | -105.7 | red |

All clusters are currently below target, so none shows green.

**5. Category**

| Category | All | Mumbai | Bengaluru |
|---|---|---|---|
| Snacks & Beverages | 86.06 | 86.17 | 85.96 |
| Dairy & Bakery | 85.95 | 87.41 | 84.49 |
| Grocery & Staples | 85.56 | 86.06 | 85.06 |
| Personal Care & Household | 84.82 | 84.69 | 84.94 |
| Ice Cream & Frozen | 83.07 | 84.23 | 81.89 |
| Fruits & Vegetables | 80.07 | 74.34 | 85.99 |

## C2. Interactivity

**City filter:** show `city` as a single-value list with "All", then Apply to Worksheets > All Using This Data Source. Keep it a normal dimension filter (not context), so Excess Late stays measured against the network late rate.

**Top N parameter:** integer, current value 5, range 3 to 8, step 1, control shown. On worksheet 4:

1. Sort Cluster descending by Excess Late.
2. Create `Show Cluster = INDEX() <= [Top N]`.
3. Put it on Filters, compute it using Cluster, and keep True.

At 5 with All cities: Whitefield, Lower Parel, Andheri West, Powai, Bandra. Top N limits by excess late orders, so some of the shown clusters may have few excess orders.

**Annotations** (their figures are all-city values; show them only when City is All, or re-word them):

| Type | Sheet | Exact text | Values referred to |
|---|---|---|---|
| Mark | 4, Whitefield bar | "Whitefield: 74.46% on time, 242.9 excess late orders" | 74.46%, 242.9 |
| Point | 2, week 4 point | "Week 4: 81.26%, down from 86.51% in week 1" | 81.26%, 86.51% |
| Area | 3, Evening bar area | "Evening 19 to 21: 70.26% on time; other day-parts 92.19% to 92.89%" | 70.26%, 92.19% to 92.89% |

## C3. Layout and refresh

Canvas: fixed size 1200 × 768, placed in this order.

| Order | Component | Position and size (x, y, w, h) | Reason |
|---|---|---|---|
| 1 | Title, data period, City filter, Top N | 0, 0, 1200, 72 | Sets the scope first |
| 2 | Compliance big number | 0, 72, 360, 296 | Answers the main question |
| 3 | Compliance by week | 360, 72, 840, 296 | Shows direction next to the level |
| 4 | By day-part | 0, 368, 400, 368 | Largest bottleneck comes first |
| 5 | By cluster | 400, 368, 400, 368 | Then where |
| 6 | By category | 800, 368, 400, 368 | Then what |
| 7 | Footnote: definition, synthetic data | 0, 736, 1200, 32 | Reference without competing for attention |

**Refresh:** daily, after the previous day's orders close. A real-time feed needs an always-on pipeline and frequent queries, which costs more to run and support, while these decisions are made in periodic reviews.
