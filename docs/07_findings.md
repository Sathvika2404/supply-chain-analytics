# 07 · Findings (historical analysis of simulated data, validated)

Period: Jan 2013 – May 2016; snapshot 31 May 2016. All figures from `outputs/results.json` and
`outputs/tables/`, re-computed in `tests/` and reconciled in Power BI (30/30).

## 1. One in nine customer orders fails OTIF, almost always because of a backorder
- **88.9%** of 66,057 customer orders shipped on time and in full; the in-full rate slipped from 89.7% (2013) to
  88.6% (2016).
- First shipments are almost never late (99.98% on time). **99.8% of OTIF failures (7,296 of 7,307) are split
  orders** shipped partly with the rest on backorder; the other 11 are 6 late complete orders and 5 never shipped.
- Backorders are where the waiting happens: every delivered backorder (100%) arrived after the expected date; split orders
  took a median 8 days but an average 70 days to complete (a long tail: 1,009 backorders arrived more than 90 days late).

## 2. Nine items cause almost all backorders
- **97.8%** of 7,651 backordered lines come from 9 of 227 items (4%): six "The Gu" t-shirt variants, a shipping
  carton, despatch tape and a tape dispenser.
- **3,080 backorders are still open**, worth $5.35M, with a median age of 393 days (1,637 older than a year), and
  **653 of 663 customers** are waiting on at least one.

## 3. The same nine items take almost all procurement spend, but their stock ledger doesn't add up
- **99.97%** of $946.7M procurement spend is on those 9 items (they are 2.7% of sales revenue).
- Their ledger records **139.4M units received against 378.5K issued**, 103–811 units received for every unit sold,
  yet only **251 units are on hand**. For the other 218 items, receipts − issues ± adjustments explains on-hand
  stock exactly.
- So the stock is being bought (and booked as received) but is not available to pick. The data cannot say why. In
  a real business this is a receiving / inventory-control exception to escalate (wrong item or unit of measure on
  receipt, goods not put away, or loss). In this simulated dataset it is an artefact of the generator; it is
  reported, not explained away.

## 4. Everything else is heavily overstocked
- The 218 reconciling items hold a median **5,731 days (15.7 years) of supply** at last year's sales rate.
- **$449.3M of $475.3M (94.5%)** of inventory value is beyond 12 months of demand; 179 items have over 5 years.
- Annualised inventory turnover is **0.04–0.06×** (days inventory outstanding 6,500–9,000). These items were bought
  for just $0.31M in 3.4 years: they are living off a huge opening stock.

## 5. Planning data is out of date, and supply is concentrated
- Suppliers delivered every PO line in **1–3 days** (average 1.4), and never late. Purchase orders promised
  19.4 days on average; the item master says 2–20 days (average 9.8). Every item's master lead time is above every
  lead time it actually achieved.
- **2 suppliers hold 99.98% of spend** (Fabrikam 71.8%, Litware 28.2%).
- Supplier lateness can't be analysed: no PO line was late (a property of the simulation).

## 6. Context
- Revenue (ex tax) $172.3M; gross margin 49.8%.
