# LGD Code Mapping

Gaon Ka Hisaab uses **LGD (Local Government Directory)** codes as canonical string identifiers (`stateLgd`, `districtLgd`, `blockLgd`, `panchayat.lgd`), while preserving portal-specific codes under `sourceIds` (`vbgramg`, `nrega`).

## Mapping Strategy
1. `python -m scraper.cli sync-lgd --state-lgd 8` downloads official LGD snapshots (`states`, `districts`, `blocks`, `pri_local_bodies`, `villages_by_blocks`) into `mappings/lgd-*.csv`.
2. Portal codes from `At_a_glance.aspx` (`state_code=27`, `district_code=2721`, `block_code=2721010`, `panchayat_code=2721006213`) are matched in hierarchical order:
   - First check `mappings/portal-to-lgd.overrides.csv` for explicit manual overrides (handles renames, newly bifurcated districts/blocks, spelling differences).
   - Match State by normalised English name (`RAJASTHAN` -> LGD `8`).
   - Match District within State by normalised English name (`AJMER` -> LGD `86`).
   - Match Block within District by normalised English name (`AJMER RURAL` -> LGD `7382`).
   - Match Gram Panchayat within Block using `villages_by_blocks` -> `pri_local_bodies` by normalised English name, Devanagari local name (`local_body_name_local`), and fuzzy fallback (difflib >= 0.88 within the same block).
3. Any unmatched portal unit is recorded in `run-report.json` under `lgdUnmatched` so maintainers can add exact rows to `mappings/portal-to-lgd.overrides.csv`.
