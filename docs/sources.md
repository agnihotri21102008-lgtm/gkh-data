# Data Sources & Phase 0 Findings

**Phase 0 Status:** GO (panchayat-level data verified for both eras without captcha)
**Pilot State:** Rajasthan (LGD code `8`, portal state code `27`)
**Verified Date:** 2026-12-01

## 1. VB-G RAM G Portal (Post-1 July 2026)
- **Entry page:** `https://vbgramgrep.dord.gov.in/VBGRAMG/vbgramg_ataglance/At_a_glance.aspx`
- **Data report:** `https://vbgramgrep.dord.gov.in/VBGRAMG/vbgramg_ataglance/all_lvl_details_new.aspx?...&page=p&fin_year=2026-2027&Digest=...`
- **Captcha:** None on `At_a_glance.aspx` / `all_lvl_details_new.aspx`. (`MISreport.aspx` IS captcha-gated and is strictly NOT used.)
- **robots.txt:** `404 Not Found` on `vbgramgrep.dord.gov.in` and `vbgramg.dord.gov.in` (no disallow directives; pipeline enforces <= 1 req/s, off-peak IST scheduling, descriptive `User-Agent`).
- **Coverage:** FY `2026-2027` from `2026-07-01` onward, including `125 Days` guarantee completion row.
- **Supplementary Delayed Payment report:** `https://vbgramgrep.dord.gov.in/VBGRAMG/homestciti.aspx` -> `delayed_payment.aspx` (no captcha, requires session cookie + Referer), provides panchayat-level delayed transaction counts and pending/delayed amounts.

## 2. Legacy MGNREGA MIS (Pre-1 July 2026 & Historical)
- **Entry page:** `https://mnregaweb2.dord.gov.in/netnrega/nrega_ataglance/At_a_glance.aspx`
- **Data report:** `https://mnregaweb2.dord.gov.in/netnrega/nrega_ataglance/all_lvl_details_new.aspx?...&page=p&fin_year=2026-2027&Digest=...`
- **Captcha:** None.
- **robots.txt:** `404 Not Found` on `mnregaweb2.dord.gov.in` and `nrega.dord.gov.in`.
- **Coverage:** 6 financial years in one HTML table: `FY 2026-2027` (Apr–Jun 2026 legacy era), `FY 2025-2026`, `FY 2024-2025`, `FY 2023-2024`, `FY 2022-2023`, `FY 2021-2022`.

## 3. LGD Directory Reference
- **Official portal:** `https://lgdirectory.gov.in/` (bulk download page `downloadDirectory.do` is captcha-gated and NOT bypassed).
- **Daily open-data Parquet mirror of LGD:** `https://ramseraph.github.io/opendata/lgd/data/metadata.json` (`states`, `districts`, `blocks`, `pri_local_bodies`, `gp_mapping`, `villages_by_blocks`), updated daily directly from LGD. Provides canonical LGD codes plus English and Hindi (`local_body_name_local`) names.

## 4. Open Questions Resolved in Phase 0
- **Works list (F3, P1):** Individual work-by-work tables with sanctioned amount and work-level status are behind sessioned/captcha MIS reports; `At_a_glance` exposes aggregate works counts (`Total No. of Works Takenup`, `Ongoing`, `Completed`). Per PRD Section 5 (F3), the UI hides the detailed Works List section when `works/{blockLgd}.json` is empty or absent, while retaining full schema and component support.
- **Funds available:** `Normative Allocation` / `Approved Labour Budget` at GP level in `At_a_glance` is `0` on the portal rather than actual bank/opening-balance funds; where funds-available is not published at GP level, the pipeline marks `fundsAvailableLakh` as `missing` (`v: null, state: "missing"`) rather than misleadingly showing `0`.
