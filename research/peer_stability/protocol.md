# Does the persistence of financial peers matter for portfolio allocation?

**Approved design | 19 December 2026 | No portfolio results**

If an investor had allocated R100,000 after the December 2025 observation, how
would the investment have performed by 30 June 2026 under equal weighting, a
preference for persistent peers or a preference for changing peers? Would a
preference for persistence also have reduced realised volatility or drawdown?

The comparison is exploratory. The existing paper has already examined this
return window for co-movement. The December share allocation for Investec also
uses information reconstructed from a later disclosure. Even with dated cluster
inputs, this is a retrospective illustration. It cannot establish what a trader
could have known at the time. Preliminary score examples informed this design.
The parameters below were approved on 19 December 2026, before the
study-wide calculation and portfolio comparison. At the time of writing, no portfolio returns and no
relationship between stability scores and returns have been computed for
either the January to June 2026 or the July to December 2026 window.

## Decisions for review

| Decision | Proposal | Why it matters |
| --- | --- | --- |
| What counts as stability? | Share of distinct peers common to both dates. | A group can grow while keeping its original core. |
| Who receives capital? | Weight 39 continuing companies, then include Glencore at its neutral weight in a separate comparison. | Investec has two listings and Glencore lacks a June history. |
| How strong is each preference? | Use the 0.1 offset for fixed weights and test random allocations around the two targets. | The fixed rule isolates the preference. The draws show how much the exact allocation matters. |
| What is the main test? | Compare the risk averse portfolio's return advantage over the neutral portfolio with shuffled score assignments. | The risk seeking portfolio's gross return difference is mechanically linked to the first one. |
| What can the study establish? | Report return, risk and concentration for one historical holding period. | A significant result would still need testing at later formation dates. |

## 1. Measure the change in an instrument's peers

Use the existing representative UMAP fit (seed 42) on 30 June and 31 December
2025. The two dated columns and ticker in
[cluster histories](../../results/longitudinal/umap/cluster_histories.csv)
are sufficient. Ignore the full-history status, flags, later memberships and
returns. Check the original and aligned group identifiers against the two
formation snapshots in [cohorts](../../validation/forward_comovement/data/cohorts.csv).
No fitting, matching or outcome-based choice of seed is needed.

Let $C$ be the intersection of the two 2025 populations. For security $i$ in
$C$, let $P_{i,t}$ contain the other members of $C$ in its group at date $t$.
Exclude $i$ at both dates. A company cannot earn persistence merely by being
present twice. Define $A=P_{i,\mathrm{June}}$ and $B=P_{i,\mathrm{December}}$.

| Measure | Definition | Interpretation |
| --- | --- | --- |
| Primary, peer-set persistence | $S_i = \lvert A\cap B\rvert / \lvert A\cup B\rvert$ | The share of distinct peers common to both dates. Both departures and additions matter. |
| Sensitivity, prior-peer retention | $R_i = \lvert A\cap B\rvert / \lvert A\rvert$ | The fraction of previous peers still present. Additions alone leave this fraction unchanged. |
| Descriptive comparator | Equality of the two aligned labels | Whether the group kept the same identifier for this instrument. |

Both fractions lie in $[0,1]$ when defined. If both sets are empty, neither
fraction is defined. If only the earlier set is empty, persistence is zero
and retention is undefined. If only the later set is empty, both equal zero.
Keep undefined values missing and retain the underlying counts. Apply no
cut-off between stable and unstable. Each score describes one transition.

For example, suppose a security initially has two peers. It retains
both and gains two more. Its persistence is $2/4$ and its retention is $2/2$.
If it instead loses both peers and becomes a singleton, both scores are zero,
even if it keeps its aligned label. Relabelling one date cannot change either
fraction because each set is formed within its own date. Section 3.6 of the
paper compares groups for alignment. Here the comparison follows a security
wherever it moves.

**Score distribution, recorded before any returns are opened.** Save and
report the number of distinct score values, the number of zero scores, and
for every security the counts behind its score: earlier peers, later peers,
shared peers and distinct peers across both dates.

**Seed sensitivity.** Seed 42 remains the primary fit. As a sensitivity
check, compute $S_i$ separately within each of seeds 42 to 46 at the two
2025 dates and average the five values for each security. Peer sets are
formed within one fit and one date, so they do not depend on cluster labels
and no alignment is needed. First check whether the seed 43 to 46 labels
from the paper's fits were saved. If they were not, reproduce them with
unchanged settings and confirm that the reproduced seed 42 labels match the
saved representative fit. Report which route was used.

## 2. Define one investable universe for all three policies

Use the 40 continuing securities representing 39 companies. This differs
from the 39 securities with three-date histories. Include Mondi even though
it later leaves the index. Exclude the December entrant Glencore (GLN) from
all three primary policies. Use the December economic groups and sectors.

Compute security scores first. Use one company budget for Investec, take the
arithmetic mean of INL and INP scores and split its weight equally between
the two securities. This avoids a double allocation to one company. If either
line is unscored, leave that company unscored. For any unscored company keep
its equal weight under all policies. Report which companies this affects.

Let $G$ count all eligible companies, $M$ be the scored subset, $m$ its size
and $s_g$ the selected company score. Each unscored company receives $1/G$.
Allocate the remaining $m/G$ among scored companies as follows.

| Policy | Initial weight for scored company $g$ |
| --- | --- |
| Neutral (equal weights) | $1/G$ |
| Risk averse (preference for persistent peers) | $(m/G)(0.1+s_g)/\sum_{h\in M}(0.1+s_h)$ |
| Risk seeking (preference for changing peers) | $(m/G)(1.1-s_g)/\sum_{h\in M}(1.1-s_h)$ |

The offset of 0.1 keeps every scored company invested, including those at
the endpoints. It fixes the maximum relative weighting at 11 to 1 within
each tilt. Report concentration so the effect of this choice is visible.
If fewer than two scored companies exist or all scores coincide, there is
no allocation contrast to test. Retain full precision until reporting.
No short sales, leverage or rebalancing are allowed.

In the full December Top 40 comparison include GLN at exactly $1/40$ for
every policy and use $G=40$. This keeps the entrant neutral and the total
budget unchanged. No invented stability score is needed.

## 3. Separate a fixed allocation from random variation

The table defines the primary portfolios. Apply each preference once, at
formation. The preference for persistent peers represents the proposed
risk-averse allocation and the preference for change represents the proposed
risk-seeking allocation. Use measured losses and volatility to judge whether
the assumed ordering of risk holds.

For the stochastic illustration keep the neutral portfolio exactly equal.
For each tilt, let $p$ be its target weights within the scored subset,
normalised to sum to one. Draw 10,000 independent allocation vectors from
$\operatorname{Dirichlet}(10m\,p)$. Scale each vector by $m/G$, restore the
fixed unscored weights and split Investec as above. Each draw has the target
allocation as its mean. The common concentration gives each tilt the same
dispersion setting, equivalent to ten units per company at equal weights.
Use NumPy PCG64 seeds 421 and 422 for risk averse and risk seeking respectively,
with companies sorted by economic group. Record the software versions.

Buy once for each draw and apply the same observed returns. Report the
median, 5th and 95th percentiles of terminal wealth, maximum drawdown and
excess return over equal weighting, plus the fraction ahead of equal
weighting. These describe allocation uncertainty along one market path.
They supply no additional independent periods for a significance test.

## 4. Execute and measure the investment

1. Finalise scores and weights after the 31 December 2025 close. Use the
   first JSE trading close in January 2026 as the common entry and the
   30 June 2026 close as the exit. The first earned return starts after
   entry. Exclude the move from the formation close to the entry close.
2. Check the existing [snapshot manifest](../../validation/forward_comovement/data/manifest.json)
   before using the frozen cohorts and price panel in that directory. Verify
   unique ticker-date keys, the common JSE calendar, positive finite prices,
   full coverage through exit and correct corporate-action treatment. Check
   every absolute daily move above 40% against corporate actions and company
   announcements. Keep genuine moves. Correct confirmed data errors from a
   second source and log each one. If a move cannot be resolved, pause the
   affected comparison and report it. Before applying this rule, list any
   such moves in the January to June 2026 panel and state how the paper's
   co-movement analysis treated them, without changing that analysis. If
   the two treatments differ for any move, stop and report it before
   continuing. With unresolved gaps, pause the affected comparison and
   report the issue. Do not trim returns, drop a company or change the entry
   date to improve coverage.
3. The primary series is the vendor adjusted close, intended to reflect
   splits and reinvested dividends. Verify the treatment before describing
   it as total return. Use close prices for a separate price-only sensitivity.
   If adjustment cannot be substantiated, report the price-only calculation
   under its own name and leave the total-return question open.
4. Assume fractional units, no taxes or financing costs and zero costs in
   the gross comparison. Let $V_{i,t}$ denote the vendor series for security
   $i$ on day $t$. With entry $e$ and security weights $w_i$, daily wealth is
   $W_t=100000\sum_i w_i V_{i,t}/V_{i,e}$. Holdings drift in value without
   resetting their weights. A later index exit does not trigger a sale.
5. Report final rand wealth, rand gain and holding-period return
   $W_T/100000-1$. Compute daily returns from adjacent wealth values,
   annualised volatility as their sample standard deviation times $\sqrt{252}$
   and maximum drawdown as the largest $1-W_t/\max_{e\le u\le t}W_u$.
   Include entry in the running maximum. Report initial sector weights,
   maximum company weight, sum of squared company weights and contributions
   to the return difference by company and sector. Record entry and exit
   turnover.

## 5. Compare the policies without counting the same evidence twice

Report the three pairwise differences in terminal return in percentage
points. For these linear weights, the three gross buy-and-hold comparisons
contain only one independent direction. Let $\bar s$ be the mean score among
scored companies and $D_+$ and $D_-$ the risk averse and risk seeking portfolio
returns less the equal-weight return. Subtracting $1/G$ from each weight gives

$$
D_-=-\frac{0.1+\bar s}{1.1-\bar s}D_+ .
$$

The ratio $(0.1+\bar s)/(1.1-\bar s)$ depends on the mean score, so its
value is known only once the scores are final. Report it then. The fixed
neutral company weights and the common split of Investec preserve this
identity. Check it against the computed gross outcomes. It need not
hold for random allocations, volatility or drawdown. Testing each difference
as independent evidence would overstate what the experiment can establish.

**One proposed two-sided test.** Use $D_+$ as the primary statistic. The
conditional null is that assigning the observed scores to the scored
companies is exchangeable relative to the realised company return paths.
Keep all paths, unscored positions and the distribution of scores fixed.
Randomly shuffle scores across scored companies 9,999 times using PCG64 seed
423. Rebuild weights on each draw. Count the observed allocation once,
following [Phipson and Smyth (2010)](https://pubmed.ncbi.nlm.nih.gov/21044043/).
Include ties when computing
$p=(1+\#\{\,|D_+^*|\ge |D_+|\,\})/10000$. Use a two-sided 5% threshold.
The result compares the tilt with random assignments of the same scores on
this path. It cannot establish that expected returns differ across regimes.
Industry, size or volatility could violate exchangeability. This p-value may
be too small, because scores and returns both cluster: peers share peer
sets, so related companies receive similar scores, and the paper shows that
cluster members' returns move together. Show the sector breakdown and the
sector-balanced check below even if the test is inconclusive.

**Required sector-balanced check.** Report this check next to the primary
result every time. Hold each sector's budget at its neutral level, the
number of companies in the sector divided by $G$. Within each sector, apply
the same 0.1-offset bias to the scored companies, keep unscored companies at
$1/G$, and normalise so the sector budget is unchanged. A sector with fewer
than two scored companies, or whose scored companies all have the same
score, keeps equal weights. The statistic is the sector-balanced $D$: the
return of the sector-balanced risk averse portfolio less the neutral return.
Pair this statistic with its own null. Shuffle scores only within sectors,
9,999 times, using PCG64 seed 427, rebuild the sector-balanced weights on
each draw and compute the two-sided p-value as above. Under this shuffle the
expected sector-balanced weights equal the neutral weights, so the shuffled
values are centred on zero. Do not test the plain $D_+$ against the
within-sector null.

**Decision wording.** Describe the December 2025 result as supported only
if the primary p-value is below 0.05. Describe it as robust to sector only
if the sector-balanced check also gives a p-value below 0.05 with the same
sign. Either way, the December 2025 study remains labelled as exploratory
development. No separate significance claims are planned for the other
contrasts or checks.

**Uncertainty over trading dates.** Resample the panel of daily security
returns after entry in synchronised circular blocks of ten consecutive
trading days. Choose starts uniformly with replacement, wrap at the end
and truncate to the original length. For each of 5,000 draws (PCG64 seed
424), compound each security's sampled returns and rebuild all three wealth
paths from their original allocations. Use the same blocks for all securities
and policies. Give the 2.5th and 97.5th percentiles of each paired difference.
This range conditions on the fitted groups and assumes that short stretches
of the series are representative. It cannot account for unobserved regimes.
The block length follows the earlier validation. The
[circular block method of Politis and Romano](https://statistics.stanford.edu/technical-reports/circular-block-resampling-procedure-stationary-data)
motivates preserving local dependence.

## 6. Checks and reporting

Vary one choice at a time. Publish the same comparisons even if signs change.

- Replace persistence with retention, then with the aligned-label indicator.
  Show where the scores and the binary label disagree. As a separate check,
  remove the other Investec listing from each Investec line's peer sets.
- Use the full December universe with GLN neutral. The sector-balanced
  comparison is the required check in Section 5, not an optional one.
  Remove one company at a time, renormalise and show dependence on outliers.
- Repeat the scores and portfolios with the seed-averaged scores from
  Section 1.
- Repeat the block ranges with five and twenty trading days (seeds 425 and
  426 respectively). Compare price-only returns and apply illustrative
  costs of 10 and 25 basis points per side to entry and exit wealth
  (multiply gross terminal wealth by $(1-c)^2$ for cost rate $c$). All three
  appetites pay the same proportional cost, so this check changes rand
  levels only: every terminal wealth falls by the same factor, the ranking
  of the appetites and the p-values are unchanged, and each difference in
  return shrinks by the same factor $(1-c)^2$.

Before reporting, reconcile ticker and company counts, verify non-negative
weights summing to one, and reconcile daily wealth with terminal holdings.
Save the dated inputs and identifiers, peer lists and counts, full-precision
weights, paths, contrast table, robustness checks and random seeds separately
from the original study. Retain the original negative co-movement finding.
Any fifth contribution and Section 4.12 must follow the verified evidence,
including null or adverse outcomes. Keep July to December 2026 outside this
note; the [June 2026 addendum](peer_portfolio_june2026_addendum.md) covers
that window under its own rules. Preserve the existing forward protocol.

## Proposed run after approval

The [score prototype](scores.py) has synthetic tests in
[test_peer_stability.py](../../tests/test_peer_stability.py). The next
stage would add `research/peer_stability/portfolio.py` and
`tests/test_peer_portfolio.py`. The runner would call the score function
and check its inputs before accessing any returns. It would refuse to
overwrite an existing output directory.

Proposed commands from the repository root, after implementing the runner
and testing its accounting on invented paths, are

```powershell
.venv/Scripts/python.exe -m unittest discover -s tests -q
.venv/Scripts/python.exe -m research.peer_stability.portfolio --output research/peer_stability/run_dec2025
git status --short --branch
```

The new directory would contain `scores.csv`, `weights.csv`,
`daily_returns.csv`, `wealth.csv`, `outcomes.csv`, `contrasts.csv`,
`attribution.csv`, `allocation_draws.csv`, `sensitivity.csv` and
`manifest.json`. Record the hashes of the dated inputs and code, parameters,
software versions and output hashes in the manifest. Keep raw vendor data
in their existing location. Report the findings for review before changing
any manuscript claim, table or figure.
