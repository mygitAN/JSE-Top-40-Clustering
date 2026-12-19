# Audit of the December 2025 peer-stability study

**Audit date: 19 December 2026 | Frozen study unchanged | No July to December 2026 returns read**

This folder checks the data behind the December 2025 study in
[../run_dec2025](../run_dec2025). It is kept apart from the frozen design
([../protocol.md](../protocol.md)) and changes none of its results. Nothing
here is an error in the frozen run that needs correcting. The findings below
are limits on how the study can be described.

| File | What it is |
| --- | --- |
| [dividend_sources.csv](dividend_sources.csv) | Dividend dates recorded by hand from company notices and other sources, with the source type of each |
| [statistical_methods.md](statistical_methods.md) | How the tests work, what they assume and when the p-value may be too small |
| `output/` | Tables written by [../audit.py](../audit.py), with a manifest of input and output hashes |

To reproduce the tables (the folder must not exist yet):

```powershell
.venv/Scripts/python.exe research/peer_stability/audit.py --output research/peer_stability/audit_dec2025/output
```

The script needs only the project `.venv` (Python 3.11, pandas). It reads the
source workbook, `data/reference/dual_listed_shares.csv`, the frozen price
snapshot (which ends on 30 June 2026) and `dividend_sources.csv`.

## 1. Dividends

**Question.** In the December 2025 data check, the adjusted series of eight
securities never stepped relative to the close during the holding window
(2 January to 30 June 2026): CFR, INL, INP, MRP, NPN, PRX, RNI and SOL. Did
any of them go ex-dividend in the window without Yahoo adjusting the price?

**How Yahoo's series behaves.** The snapshot was downloaded in early July 2026.
Yahoo adjusts all earlier prices on each ex-date, so a dividend shows up inside
the window only if its JSE ex-date falls after the 2 January entry close and
on or before 30 June 2026. An ex-date in July or later scales the whole window
by one factor and leaves returns unchanged.

**Result: no discrepancy.** None of the eight has an announced ex-date in the
window, and Yahoo's adjustment days outside the window match the announced
ex-dates (table `output/dividend_check.csv`):

| Security | Yahoo adjustment days | Announced ex-dates | In window |
| --- | --- | --- | --- |
| CFR Richemont | 2025-09-17 | 2025-09-17; next 2026-09-16 | none |
| INL, INP Investec | 2025-08-13, 2025-12-10 | 2025-12-11 (LSE); next 2026-08-19 | none |
| MRP Mr Price | 2025-07-02, 2025-12-10 | 2025-12-10; next 2026-07-01 | none |
| NPN Naspers | 2025-12-03 | 2025-12-03; 2026 dividend awaits approval | none |
| PRX Prosus | 2025-10-30 | 2025-10-29 (JSE); 2026 dividend awaits approval | none |
| RNI Reinet | 2025-09-10 | 2025-09-10; next expected late August 2026 | none |
| SOL Sasol | none | no dividend declared since February 2024 | none |

Points to note:

- **Mr Price** is the closest case. Its last day to trade cum dividend for the
  2026 final dividend (592.8 cents) was 30 June 2026, the study's exit date, so
  the dividend went ex on 1 July and was not earned by a holder who sold at the
  30 June close. The frozen treatment is correct.
- **Prosus**: Yahoo adjusts on 30 October 2025, one day after the JSE ex-date
  given in a summary of the 21 October 2025 announcement. This is outside the
  window and does not affect the study.
- **Source strength varies.** Naspers, Sasol, Mr Price and the 2026 Richemont
  and Prosus items were read from the company documents. Investec's own pages
  and SENS refused automated access, so Investec rests on secondary dividend
  sites; Reinet rests on a summary of its SENS. Each row of
  `dividend_sources.csv` states its source type.
- **Not checked:** the dividend amounts behind the 33 other securities'
  adjustments. The frozen price-only check gives the same primary difference
  (+3.35 points), so dividend treatment does not drive the contrast.

## 2. Point-in-time availability of the December 2025 inputs

**Question.** Was every input to the December 2025 clusters public by
31 December 2025?

The source workbook records, for each security and input, an evidence status,
the reporting period, the publication date and the source. `audit.py` classes
each of the 533 December 2025 records (41 securities, 13 inputs) as:

- **verified**: the workbook's evidence gate passed and, for a publication,
  it was dated on or before 31 December 2025;
- **unavailable at the formation date**: the value uses information published
  later;
- **unverifiable**: no archived as-of source confirms the value, although
  nothing shows it used later information.

| Input | Verified | Unavailable at formation | Unverifiable | Model features that use it |
| --- | ---: | ---: | ---: | --- |
| Revenue | 40 | 0 | 1 (RNI) | log revenue / cap |
| EPS | 40 | 0 | 1 (RNI) | earnings yield |
| Index membership | 41 | 0 | 0 | universe |
| 1Y return, beta, volatility | 0 | 0 | 41 each | return, beta, volatility |
| Dividend yield | 0 | 0 | 41 | dividend yield |
| Average volume | 0 | 0 | 41 | log turnover |
| Close price | 0 | 0 | 41 | earnings yield, dividend yield, cap-based features |
| Shares outstanding | 0 | 2 (INL, INP) | 39 | log market cap, log revenue / cap, log turnover |
| Market cap | 0 | 2 (INL, INP) | 39 | log market cap, log revenue / cap |
| Sector | 0 | 0 | 41 | none (comparison only) |
| P/E | 0 | 0 | 41 | none (earnings yield is used) |

What this means, input by input:

- **Revenue and EPS are clean.** All 40 sourced values come from annual
  results published between 13 February and 25 November 2025, before the
  formation date, on their original as-published basis. Reinet's are missing
  and replaced by June 2025 medians, which were known at the time.
- **Market inputs use no later prices.** Every trailing window runs from
  1 January to 31 December 2025. They are unverifiable rather than verified
  because the series is a later download from Yahoo, not an archived as-of
  extract, so later vendor corrections cannot be ruled out. Anglo American's
  volume could not be rebuilt through its corporate action and is imputed.
- **Shares are the weak point.** All share counts are a reconstruction the
  workbook marks UNVERIFIED, with "no guarantee this share basis was available
  at snapshot". Three of the eight features depend on them.
- **Investec is the one confirmed use of later information.** Its December
  2025 split between the two lines is the average of the June 2025 and June
  2026 disclosed fractions, and the June 2026 notice is dated 10 June 2026.
  Compared with the June 2025 fraction (the latest known on 31 December 2025),
  the effect is at most 0.0028 in log10 units, or 0.0017 of the June 2025
  scaling range (`output/investec_split.csv`). Log revenue / cap is unaffected
  because it uses group totals. The clusters were not refitted to confirm that
  no assignment changes; the shift is far smaller than the gaps between
  clusters, but that has not been tested.
- **Sector labels are current**, not as of the formation date. They are not a
  clustering input but they define the sector-balanced check and the sector
  attribution.
- The workbook's own strict gate admits **no** row as fully point-in-time
  ready, because shares, market cap and sector are unverified throughout.
  `data/processed/Top40_Retrospective_Model_Method_v1.json` already states the
  inputs are "not point-in-time investor-observable" and are not for
  "no-look-ahead headline portfolio performance".

### Hindsight in the design

Data timing is only part of the question. The choices behind the clusters and
the portfolio were made with later knowledge:

- the UMAP settings and k=8 are first recorded in this repository on
  7 November 2026 and the eight-feature set on 14 November 2026, after the
  January to June 2026 window had passed (the notebook and paper label them
  pilot-informed, not pre-registered; earlier exploration outside the
  repository is not recorded here);
- the peer-stability score and the portfolio design were written in December
  2026, after the paper's co-movement analysis of the same window
  ([../protocol.md](../protocol.md) says so).

### Implications

- **Clustering.** The fundamentals meet the point-in-time standard. The market
  inputs use no later prices but cannot be certified. The share-based features
  are the main unverified risk. The Investec split is a small, documented use
  of later information.
- **Portfolio study.** Entry (2 January 2026 close) follows formation, so the
  return measurement itself has no look-ahead. But the scores inherit the input
  limits above, the sector check uses current labels, and the design was set
  with hindsight. The study can be described as a retrospective, exploratory
  illustration. It cannot be described as an implementable or no-look-ahead
  investment strategy.

## Outstanding

1. Point-in-time share counts for all 41 securities (issuer, JSE or vendor
   archive). This is the largest open item and affects three features.
2. A refit of the December 2025 clusters with Investec's June 2025 fraction,
   to confirm the later disclosure changes no assignment. This is a new
   sensitivity and needs approval before it is run.
3. Dated sector classifications at 31 December 2025.
4. Investec and Reinet dividend dates from the primary notices, read in a
   browser because automated access was refused or unavailable.
5. Dividend amounts for the 33 securities whose adjustments were not checked.
