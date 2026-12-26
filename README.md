# Quick-Commerce Delivery SLA Diagnostic

The data is synthetic. Blinkit, Mumbai and Bengaluru only frame the scenario.

Run order: `python make_data.py`, `python clean.py`, `python pipeline.py`, `python analysis.py` (needs pandas).

The outputs below are pasted from these scripts. A3 onward uses delivered orders; late means `delivery_minutes > 10`.

## A1. Clean data

```text
step  rows
                    Raw rows 20702
Exact duplicate rows removed   240
        Test records removed    30
                  Clean rows 20432
                   Cancelled   660
                   Delivered 19772
```

- **Remove exact duplicates:** skipping this would count 240 rows twice and distort order counts and rates.
- **Remove test records:** skipping this would add 30 fake delivered orders of 1.0 minute, which would raise compliance and set a false minimum.
- **Take city and cluster from `dark_stores.csv`:** skipping this would split each city across several spellings and leave no cluster to segment by.

## A2. KPI card

| Field | Value |
|---|---|
| Name | SLA Compliance |
| Definition | Share of delivered orders that reach the doorstep within 10 minutes of the order |
| Question Answered | How often do we keep the 10-minute promise? |
| Formula | delivered orders with `delivery_minutes <= 10` ÷ delivered orders |
| Counted On | Delivered orders; cancelled orders and test records excluded |
| Cut By | City, week, day-part, cluster, category |
| Target | 90% in every city |
| Starting Point | 84.26% (2 to 29 November 2026) |
| Owner | Regional operations director |
| Source | `orders_clean.csv`, built by `clean.py` |

```text
Compliance with <= 10: 84.26%
Compliance with <  10: 83.38%
Delivered orders at exactly 10.0 minutes: 173
```

I publish the `<= 10` version (84.26%) because the brief defines an order at exactly 10.0 minutes as on time. One symbol moves 173 orders from on time to late and changes compliance by about 0.9 points (84.26% against 83.38%).

## A3. Baseline in SQL and pandas

Queries: `sql/a3_overall.sql`, `sql/a3_by_city.sql`, `sql/a3_by_week.sql`.

```text
-- sql/a3_overall.sql
 delivered  on_time  compliance_pct
     19772    16659           84.26
-- sql/a3_by_city.sql
     city  delivered  on_time  compliance_pct
Bengaluru       9825     8343           84.92
   Mumbai       9947     8316           83.60
-- sql/a3_by_week.sql
 week  delivered  compliance_pct
    1       4936           86.51
    2       4960           85.52
    3       4935           83.73
    4       4941           81.26
pandas overall: 84.26
pandas by city: {'Bengaluru': 84.92, 'Mumbai': 83.6}
SQL and pandas agree within 0.05 points: yes
```

The two methods agree overall and by city. Both cities are below the 90% target.

## A4. Stakeholders

| | Low interest | High interest |
|---|---|---|
| **High influence** | **Keep satisfied:** finance (share cost impact when an action needs money) | **Manage closely:** regional operations director, city operations heads (weekly review) |
| **Low influence** | **Monitor:** none of the five roles | **Keep informed:** dark-store managers, data team (weekly store figures and definitions) |

| Ask | Need | Build |
|---|---|---|
| "Find out where the misses come from" | Know which segments to act on first, and who owns each | Ranked bottleneck list, regional dashboard and decision memo |

**Need sentence:** The regional operations director needs to review the largest sources of late orders every week so that both cities can move towards 90% compliance.

## B1. By time of day

Query: `sql/b1_day_part.sql`.

```text
day_part  orders  late_orders  compliance_pct
  Morning    3509          274           92.19
   Midday    3253          240           92.62
Afternoon    3739          268           92.83
  Evening    7387         2197           70.26
    Night    1884          134           92.89
```

Evening (19 to 21) complies at 70.26%, while the other four day-parts all sit between 92.19% and 92.89%.

## B2. By cluster

Query: `sql/b2_cluster_rank.sql`.

```text
city      cluster  orders  late_orders  compliance_pct  worst_rank
Bengaluru   Whitefield    2478          633           74.46           1
Bengaluru  Koramangala    2473          289           88.31           2
Bengaluru  Indiranagar    2399          276           88.50           3
Bengaluru   HSR Layout    2475          284           88.53           4
   Mumbai  Lower Parel    2534          420           83.43           1
   Mumbai Andheri West    2466          404           83.62           2
   Mumbai        Powai    2460          402           83.66           3
   Mumbai       Bandra    2487          405           83.72           4
```

Whitefield stands apart at 74.46% against 88.31% to 88.53% for the other Bengaluru clusters, while the Mumbai ranks are not meaningful because all four lie between 83.43% and 83.72%.

## B3. By category

```text
category  orders  late_orders  compliance_pct  excess_late
           Dairy & Bakery    2912          409           85.95        -49.5
      Fruits & Vegetables    3874          772           80.07        162.1
        Grocery & Staples    5429          784           85.56        -70.8
       Ice Cream & Frozen    2387          404           83.07         28.2
Personal Care & Household    1877          285           84.82        -10.5
       Snacks & Beverages    3293          459           86.06        -59.5

Compliance % by category and city
city                 Bengaluru  Mumbai
category                              
Fruits & Vegetables      85.99   74.34
Ice Cream & Frozen       81.89   84.23

Compliance % by category and period
period               Evening  Other hours
category                                 
Fruits & Vegetables    61.35        88.77
Ice Cream & Frozen     72.34        93.67

Two weakest categories by city and period
           category      city      period  orders  late_orders  compliance_pct  excess_late
Fruits & Vegetables Bengaluru     Evening     592          178           69.93         84.8
Fruits & Vegetables Bengaluru Other hours    1314           89           93.23       -117.9
Fruits & Vegetables    Mumbai     Evening     637          297           53.38        196.7
Fruits & Vegetables    Mumbai Other hours    1331          208           84.37         -1.6
 Ice Cream & Frozen Bengaluru     Evening     585          169           71.11         76.9
 Ice Cream & Frozen Bengaluru Other hours     591           44           92.55        -49.0
 Ice Cream & Frozen    Mumbai     Evening     601          159           73.54         64.4
 Ice Cream & Frozen    Mumbai Other hours     610           32           94.75        -64.0
```

Fruits & Vegetables weakness survives in Mumbai (74.34%, and still 84.37% outside Evening) but not in Bengaluru (85.99%). Ice Cream & Frozen weakness does not survive the Evening split, since outside Evening it complies at 93.67%; its low total reflects how many of its orders fall in Evening.

## B4. Top 3 bottleneck patterns

`excess late orders = late orders in segment − orders in segment × overall late rate`

```text
Overall late rate: 15.74%

 day_part  orders  late_orders  compliance_pct  excess_late
  Evening    7387         2197           70.26       1034.0
    Night    1884          134           92.89       -162.6
   Midday    3253          240           92.62       -272.2
  Morning    3509          274           92.19       -278.5
Afternoon    3739          268           92.83       -320.7

     cluster  orders  late_orders  compliance_pct  excess_late
  Whitefield    2478          633           74.46        242.9
 Lower Parel    2534          420           83.43         21.0
Andheri West    2466          404           83.62         15.7
       Powai    2460          402           83.66         14.7
      Bandra    2487          405           83.72         13.4
 Koramangala    2473          289           88.31       -100.4
 Indiranagar    2399          276           88.50       -101.7
  HSR Layout    2475          284           88.53       -105.7

     city                  category  orders  late_orders  compliance_pct  excess_late
   Mumbai       Fruits & Vegetables    1968          505           74.34        195.1
Bengaluru        Ice Cream & Frozen    1176          213           81.89         27.8
   Mumbai        Ice Cream & Frozen    1211          191           84.23          0.3
Bengaluru            Dairy & Bakery    1451          225           84.49         -3.5
   Mumbai Personal Care & Household     934          143           84.69         -4.1
Bengaluru Personal Care & Household     943          142           84.94         -6.5
Bengaluru         Grocery & Staples    2704          404           85.06        -21.7
Bengaluru        Snacks & Beverages    1645          231           85.96        -28.0
   Mumbai        Snacks & Beverages    1648          228           86.17        -31.5
Bengaluru       Fruits & Vegetables    1906          267           85.99        -33.1
   Mumbai            Dairy & Bakery    1461          184           87.41        -46.0
   Mumbai         Grocery & Staples    2725          380           86.06        -49.0

Late orders: 3113; allowed at 90%: 1977; to remove: 1136

Mean distance (km)
whitefield
Other clusters    0.92
Whitefield        1.65
```

| Rank | Segment | Orders | Compliance | Excess late |
|---|---|---|---|---|
| 1 | Evening (19 to 21) | 7,387 | 70.26% | 1,034.0 |
| 2 | Whitefield cluster | 2,478 | 74.46% | 242.9 |
| 3 | Mumbai × Fruits & Vegetables | 1,968 | 74.34% | 195.1 |

1. **Evening:** orders placed from 19 to 21 miss the promise far more often than at any other time. *Hypothesis:* the order peak exceeds picking, packing or rider capacity.
2. **Whitefield:** this cluster is late much more often than the other seven. *Hypothesis:* longer trips (mean 1.65 km against 0.92 km elsewhere) use up more of the 10 minutes.
3. **Mumbai Fruits & Vegetables:** this pair is late more often than other Mumbai categories. *Hypothesis:* weighing, quality checks or produce layout add picking time.

The three segments overlap, so their excess late orders must not be added together.

## B5. Evidence check

`gap = mean(segment) − mean(comparison)`, `SE = √(s₁²/n₁ + s₂²/n₂)`, `95% CI = gap ± 1.96 × SE` (minutes)

```text
comparison   n1    n2  gap_min    se  ci_low  ci_high includes_zero
           Evening vs other day-parts 7387 12385    2.077 0.039   2.001    2.153            no
         Whitefield vs other clusters 2478 17294    1.342 0.055   1.233    1.450            no
Mumbai F&V vs other Mumbai categories 1968  7979    1.326 0.064   1.201    1.451            no
      Ice Cream vs Grocery, all hours 2387  5429    0.230 0.067   0.098    0.361            no
Ice Cream vs Grocery, outside Evening 1201  3441   -0.110 0.069  -0.245    0.024           yes
```

- **Evening vs other day-parts:** the interval excludes zero.
- **Whitefield vs other clusters:** the interval excludes zero.
- **Mumbai Fruits & Vegetables vs other Mumbai categories:** the interval excludes zero.
- **Ice Cream vs Grocery, all hours:** the interval excludes zero.
- **Ice Cream vs Grocery, outside Evening:** the interval includes zero.

Together, the last two show that Ice Cream & Frozen is not a bottleneck in its own right. Its all-hours gap disappears once Evening orders are removed, which points to order timing.

## C1. Five worksheets

See `dashboard_spec.md`, section C1. The values come from A3, B1, B2, B3 and this output:

```text
city  Bengaluru  Mumbai
week                   
1         86.83   86.18
2         86.24   84.82
3         84.66   82.79
4         81.86   80.68 

city       Bengaluru  Mumbai
day_part                    
Afternoon      93.01   92.65
Evening        72.01   68.54
Midday         92.23   93.00
Morning        92.41   91.97
Night          92.66   93.12 

city                       Bengaluru  Mumbai
category                                    
Dairy & Bakery                 84.49   87.41
Fruits & Vegetables            85.99   74.34
Grocery & Staples              85.06   86.06
Ice Cream & Frozen             81.89   84.23
Personal Care & Household      84.94   84.69
Snacks & Beverages             85.96   86.17 

     city      cluster  orders  late_orders  compliance_pct  excess_late
Bengaluru   Whitefield    2478          633           74.46        242.9
   Mumbai  Lower Parel    2534          420           83.43         21.0
   Mumbai Andheri West    2466          404           83.62         15.7
   Mumbai        Powai    2460          402           83.66         14.7
   Mumbai       Bandra    2487          405           83.72         13.4
Bengaluru  Koramangala    2473          289           88.31       -100.4
Bengaluru  Indiranagar    2399          276           88.50       -101.7
Bengaluru   HSR Layout    2475          284           88.53       -105.7
```

## C2. Interactivity

See `dashboard_spec.md`, section C2.

## C3. Layout and refresh

See `dashboard_spec.md`, section C3.

## D1. First-read prompt

```text
Task: Give a first read of orders_raw.csv.

Context: Columns: order_id (text), customer_id (text), store_id (text), city (text), order_ts (datetime), category (text), items (integer), order_value_inr (integer, INR), distance_km (decimal), delivery_minutes (decimal, blank if cancelled), status (delivered or cancelled). A delivered order is on time when delivery_minutes <= 10.

Constraints: Use only the listed columns. Compute every number with code. List assumptions instead of guessing. Say when a number cannot be computed. Do not state causes the data cannot show.

Format:
1. Rows, columns, date range.
2. Column profile: type, missing, distinct, min and max.
3. Quality issues with counts.
4. Three headline numbers, each with its code.
5. Questions for the data owner.
```

## D2. Audit of the draft

Setup for the proof lines:

```python
raw = pd.read_csv("orders_raw.csv")
orders = pd.read_csv("orders_clean.csv", parse_dates=["order_ts"])
d = orders[orders.status == "delivered"].copy()
d["late"] = d.delivery_minutes > 10
d["week"] = (d.order_ts - pd.Timestamp("2026-11-02")).dt.days // 7 + 1
```

1. **Claim:** "The file holds 20,702 orders"
   - **Correct:** it holds 20,702 rows; there are 20,432 distinct orders after cleaning, of which 19,772 were delivered.
   - **Proof:** `len(raw), orders.order_id.nunique(), len(d)`
   - **Type:** raw rows counted as orders.
2. **Claim:** "Mumbai delivered 3,380 orders."
   - **Correct:** 9,947.
   - **Proof:** `((raw.city == "Mumbai") & (raw.status == "delivered")).sum()` gives 3,380; `(d.city == "Mumbai").sum()` gives 9,947.
   - **Type:** uncleaned category labels.
3. **Claim:** "Average customer satisfaction is 4.2 out of 5"
   - **Correct:** it cannot be computed; there is no satisfaction column.
   - **Proof:** `list(raw.columns)`
   - **Type:** fabricated metric.
4. **Claim:** "the 10-minute promise is met for almost every order"
   - **Correct:** the mean is 7.68 minutes, but 3,113 orders (15.74%) were late.
   - **Proof:** `d.delivery_minutes.mean(), d.late.sum(), d.late.mean()`
   - **Type:** average used in place of a share.
5. **Claim:** "The fastest delivery took 1.0 minute"
   - **Correct:** 2.6 minutes; 1.0 comes from test records.
   - **Proof:** `raw.delivery_minutes.min(), d.delivery_minutes.min()`
   - **Type:** test data not removed.
6. **Claim:** "a 12-point drop"
   - **Correct:** 86.51% to 81.26% is a 5.25-point drop.
   - **Proof:** `(1 - d.groupby("week").late.mean()) * 100`
   - **Type:** arithmetic error.
7. **Claim:** "Late deliveries are caused by a shortage of riders."
   - **Correct:** cause unknown; there is no rider data. A rider shortage is only a Hypothesis.
   - **Proof:** `[c for c in raw.columns if "rider" in c]` is empty.
   - **Type:** unsupported causal claim.
8. **Claim:** "skyrocketing everywhere, so the worst cluster should be closed"
   - **Correct:** clusters fell by 3.30 to 7.70 points; other-hours compliance held (92.29% week 1, 92.44% week 4). Whitefield, the worst cluster, fell the least. Nothing here supports closing it.
   - **Proof:** `1 - d.pivot_table(index="cluster", columns="week", values="late")`, and the E3 table.
   - **Type:** overgeneralisation leading to an unsupported recommendation.

```text
1. raw rows: 20702 | distinct clean orders: 20432 | delivered: 19772 | dates: 2026-11-02 to 2026-11-29
2. raw rows spelled exactly 'Mumbai' and delivered: 3380 | clean Mumbai delivered: 9947
3. columns: ['order_id', 'customer_id', 'store_id', 'city', 'order_ts', 'category', 'items', 'order_value_inr', 'distance_km', 'delivery_minutes', 'status']
4. mean minutes: 7.68 | late orders: 3113 (15.74%)
5. raw minimum: 1.0 | from test_01: ['test_01'] | clean minimum: 2.6
6. week 1: 86.51 | week 4: 81.26 | drop in points: 5.25
7. columns mentioning riders: []
8. compliance % by cluster and week
week              1      2      3      4  change_w1_w4
cluster                                               
Andheri West  87.73  86.12  80.06  80.54         -7.19
Bandra        85.01  84.80  85.45  79.68         -5.33
HSR Layout    91.71  90.79  87.56  84.01         -7.70
Indiranagar   89.30  88.98  89.73  85.84         -3.46
Koramangala   90.50  89.66  88.79  84.35         -6.15
Lower Parel   86.52  83.78  81.82  81.65         -4.87
Powai         85.49  84.59  83.99  80.80         -4.69
Whitefield    76.50  75.83  72.05  73.20         -3.30
```

## D3. Reusable pipeline

`python pipeline.py`:

```text
step  rows
                    Raw rows 20702
Exact duplicate rows removed   240
        Test records removed    30
                  Clean rows 20432
                   Cancelled   660
                   Delivered 19772
Overall compliance: 84.26%
Bengaluru: 84.92%
Mumbai: 83.60%
Worst cluster: Whitefield (74.46%)
```

## E1. Decision memo

To: Operations Director

**Decision Required**

Approve a four-week plan targeting Evening first, then Whitefield and Mumbai Fruits & Vegetables.

**What We Found**

From 2 to 29 November, compliance was 84.26% against the 90% target (Mumbai 83.60%, Bengaluru 84.92%). It fell from 86.51% in week 1 to 81.26% in week 4, mainly because Evening compliance fell. Meeting 90% over this period would have needed 1,136 fewer late orders.

**Evidence**

| Pattern | Orders | Compliance | Excess late vs network late rate | Gap in mean minutes, 95% CI |
|---|---|---|---|---|
| Evening vs other day-parts | 7,387 | 70.26% | 1,034.0 | 2.08 (2.00 to 2.15) |
| Whitefield vs other clusters | 2,478 | 74.46% | 242.9 | 1.34 (1.23 to 1.45) |
| Mumbai F&V vs other Mumbai categories | 1,968 | 74.34% | 195.1 | 1.33 (1.20 to 1.45) |

**Recommendation**

- Audit Evening picking, packing and rider queues with timestamps. Owner: city operations heads. Due: 8 January 2027.
- Trial extra Evening capacity in selected stores against comparable stores. Owner: city operations heads. Due: 22 January 2027.
- Map Whitefield trips and test tighter store coverage. Owner: managers of stores S15 and S16. Due: 15 January 2027.
- Time the picking of Mumbai Fruits & Vegetables orders. Owner: Mumbai operations head. Due: 15 January 2027.

**Next Steps**

- Add rider, staffing, weather and stage-timestamp data (data team, 15 January 2027).
- Review trial compliance against the November baseline and comparison stores on 29 January 2027.

**Limitations**

The data is synthetic and covers four weeks. The cause of the Evening slowdown is unknown; capacity is a Hypothesis. The cause of the Whitefield and Mumbai produce delays is also unknown; distance and handling time are Hypotheses.

Do not treat these as bottlenecks of their own:

- Ice Cream & Frozen: outside Evening, its gap against Grocery & Staples includes zero.
- Mumbai cluster ranks: all four are close (83.43% to 83.72%).

## E2. Explainer for dark-store managers

**84% compliance** means that out of every 100 orders we delivered, about 84 reached the customer within 10 minutes and about 16 were late.

**Why is an average under 8 minutes not enough?** An average mixes fast and slow orders. Many quick deliveries can pull it down while other customers still wait more than 10 minutes. Our promise is about each order, so we count how many met it.

**What is a 95% interval?** We measure a difference from a limited set of orders, so it has some uncertainty. For example, Evening orders took about 2.08 minutes longer on average than other orders. The 95% interval, 2.00 to 2.15 minutes, is the range of differences that fits the data well. It does not include zero, so chance alone is a very unlikely explanation. It does not tell us why Evening is slower, and it is not the range of individual delivery times.

**What can you do?** Watch your Evening orders, note where they wait (picking, packing or rider pickup) and share this with your city operations head.

## E3. Extension X3: trend

```text
week  evening_share_pct  evening_compliance  other_compliance  overall
    1              35.09               75.81             92.29    86.51
    2              36.01               72.17             93.04    85.52
    3              37.75               69.03             92.64    83.73
    4              40.60               64.91             92.44    81.26
Change week 1 to 4: -5.25 points = Evening share -0.91 + Evening compliance -4.43 + other-hours compliance 0.09
```

The fall comes from **both**, mainly from falling Evening compliance. Evening's share rose from 35.09% to 40.60%, and compliance inside Evening fell from 75.81% to 64.91%, while other hours stayed between 92.29% and 93.04%. Of the 5.25-point fall, about 4.43 points come from Evening compliance and 0.91 from the higher Evening share, offset by 0.09 from other hours.

## E4. AI-use log

An AI assistant produced the first version of the code and written answers. Script checks confirm the row-count checkpoints and SQL-pandas agreement. They do not replace my own review.

| Tool | Task | Prompt summary | What it got wrong | What I changed |
|---|---|---|---|---|
| Claude Sonnet 5.6 | Code, analysis, draft answers, dashboard spec | Project brief, "perform this and give all steps" | One pasted D2 output line did not match my run’s formatting | Replaced it with the line from my run |

**Validation note**

- **Sources:** the project brief and data generated by `make_data.py`.
- **AI Usage:** as in the table.
- **Manual Checks:** Ran `pipeline.py` and `analysis.py` on Python 3.10.1 and compared the output with this README.
- **Changes Made:** Updated D2 output line 5.
- **Analysis Limits:** synthetic data, four weeks; no rider, weather or staffing columns; causes are Hypotheses; intervals treat orders as independent and do not adjust for multiple comparisons.

## E5. Engineering and documentation quality

Files: `README.md`, `make_data.py` (unchanged), `clean.py`, `pipeline.py`, `analysis.py`, `sql/`, `dashboard_spec.md`. Scripts run from a clean checkout in the order shown at the top. Each SQL file opens with the question it answers. The repository holds no secrets.
