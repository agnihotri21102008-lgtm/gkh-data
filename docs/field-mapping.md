# Field Mapping — Portal HTML to Block Shard Schema

All values in `GridView1` on `all_lvl_details_new.aspx` are parsed by exact label matching (case-insensitive, whitespace-normalised).

| Canonical Metric (`metrics.*`) | VB-G RAM G HTML Label | Legacy MGNREGA HTML Label | Unit / Type | Missing Rule |
|---|---|---|---|---|
| `fundsAvailableLakh` | — (GP `Normative Allocation` is `0`/unallocated) | — (GP `Approved Labour Budget` is `0`/unallocated) | float (₹ lakh) | `missing` (`v: null`) unless verifiable opening/release available |
| `expenditureLakh` | `Total Exp(Rs. in Lakhs.)` | `Total Exp(Rs. in Lakhs.)` | float (₹ lakh, 2 dp) | `missing` if blank/`NaN` |
| `wageExpLakh` | `Wages including (skilled/Semiskilled)(Rs. In Lakhs)` | `Wages(Rs. In Lakhs)` | float (₹ lakh, 2 dp) | `missing` if blank/`NaN` |
| `materialExpLakh` | `Material(Rs. In Lakhs)` | `Material and skilled Wages(Rs. In Lakhs)` | float (₹ lakh, 2 dp) | `missing` if blank/`NaN` |
| `jobCardHouseholds` | `Total No. of JobCards issued` | `Total No. of JobCards issued` | int | `missing` if blank/`NaN` |
| `activeWorkers` | `Total No. of Active Workers` | `Total No. of Active Workers` | int | `missing` if blank/`NaN` |
| `householdsWorked` | `Total Households Worked` | `Total Households Worked` | int | `missing` if blank/`NaN` |
| `persondays` | `Persondays of Central Liability so far` | `Persondays of Central Liability so far` | int | `missing` if blank/`NaN` |
| `avgDaysPerHousehold` | `Average days of employment provided per Household` | `Average days of employment provided per Household` | float (2 dp) | `missing` if blank/`NaN` |
| `householdsCompletedGuarantee` | `Total No. of HHs Completed 125 Days of Wage Employment` | `Total No of HHs completed 100 Days of Wage Employment` | int | `missing` if blank/`NaN` |
| `paymentsOnTimePct` | `% payments gererated within 15 days` | `% payments gererated within 15 days` | float (2 dp) | `missing` if blank/`NaN` |
| `pendingWagesLakh` | `delayed_payment.aspx` Total Delayed Amount (Rs -> Lakhs) | — (not in legacy `At_a_glance`) | float (₹ lakh, 2 dp) | `missing` if not matched/unavailable |

## Era & Period Rules
- **FY 2026-27** contains up to two separate periods:
  1. `scheme: "MGNREGA"`, `from: "2026-04-01"`, `to: "2026-06-30"`, `guaranteedDays: 100`
  2. `scheme: "VBGRAMG"`, `from: "2026-07-01"`, `to: <asOf>`, `guaranteedDays: 125`
- **FY 2021-22 .. 2025-26** contain one period: `scheme: "MGNREGA"`, `from: "{start}-04-01"`, `to: "{end}-03-31"`, `guaranteedDays: 100`.
