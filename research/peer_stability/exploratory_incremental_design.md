# Exploratory design: does peer persistence add information beyond conventional characteristics?

**Draft for approval | Written 19 December 2026, after the December 2025 results | Exploratory, not confirmatory or pre-registered | No results computed**

## 0. Status and scope

This design was written after the December 2025 portfolio results were seen.
Every result it produces is exploratory. It does not change the frozen design
([protocol.md](protocol.md)), the December 2025 result, or the held-out June
2026 test ([peer_portfolio_june2026_addendum.md](peer_portfolio_june2026_addendum.md)).
Nothing here may be used to choose the stability definition, block length,
allocation strength, seed or threshold of the June 2026 test.

Scope: the December 2025 formation and its January to June 2026 returns only,
the same frozen price snapshot, and the same 39 companies. No July to December
2026 data is used.

**Central question.** Does temporal peer-group persistence contain economic
information beyond conventional financial characteristics?

## 1. Hypotheses

- **E1 (descriptive).** Persistence and retention rank companies differently
  because they treat newly arrived peers differently.
- **E2.** Across the 39 companies, persistence is related to January to June
  2026 returns after allowing for one conventional characteristic at a time:
  trailing volatility, beta, trailing one-year return (momentum) or size.
- **E3 (descriptive).** The risk averse allocation's lower volatility and
  drawdown are explained by its overlap with a low-volatility or low-beta
  allocation.

## 2. The two stability measures

For a continuing security with earlier peers $A$ and later peers $B$ (other
continuing securities in its cluster):

$$
S = \frac{|A\cap B|}{|A\cup B|}, \qquad R = \frac{|A\cap B|}{|A|},
\qquad R = S\left(1 + \frac{|B\setminus A|}{|A|}\right).
$$

So $R \ge S$, with equality only when no new peers arrive. Persistence
penalises both departures and arrivals. Retention penalises departures only.

Illustration from the published memberships (no returns): Impala Platinum's
June 2025 peers were Northam and Sibanye-Stillwater. In December 2025 it kept
both and gained AngloGold Ashanti, Gold Fields, Harmony and Valterra. Its
retention is $2/2 = 1$, but its persistence is $2/6 = 0.33$. A growing group
therefore looks fully stable under retention and fairly unstable under
persistence. This is the main mechanism to examine.

Cluster size also matters. In a small cluster one change moves the score a
lot, and a company left alone scores zero. The scores take only a few distinct
values and partly encode group size, which itself reflects the features.

## 3. Descriptive comparisons (no returns)

For the 40 securities and 39 companies of the December 2025 study:

1. **Peer accounting.** For each company: $|A|$, $|B|$, retained, departed
   and arrived peers, $S$ and $R$.
2. **Agreement.** Spearman rank correlation between $S$ and $R$ (and with the
   aligned-label indicator and seed-averaged score), a cross-tabulation of
   score values, and the companies whose ranks differ most.
3. **Weights.** Risk averse company weights under $S$ and under $R$: the
   difference for each company and sector, and half the sum of absolute
   differences (the share of the portfolio that differs).
4. **Scores and features.** Spearman correlations of $S$ and $R$ with each of
   the eight scaled December 2025 features, with the June to December 2025
   change in each feature, and the mean score by sector. Some correlation is
   expected, because the clusters are built from these features.

## 4. Benchmark allocations (January to June 2026 returns)

**Signals,** measured at 31 December 2025 from the model inputs (so they carry
the limits recorded in [audit_dec2025](audit_dec2025/README.md)):

| Allocation | Signal (higher means more weight) |
| --- | --- |
| Persistence (frozen) | $S$ as in the frozen run |
| Persistence, ranked | rank percentile of $S$ |
| Retention, ranked | rank percentile of $R$ |
| Low volatility | 1 minus the rank percentile of trailing one-year volatility |
| Low beta | 1 minus the rank percentile of one-year beta |
| Momentum | rank percentile of the one-year price return to 31 December 2025 |

Momentum here is the trailing twelve-month price return, without the usual
one-month skip, because the inputs hold only the one-year return.

**Comparable construction.** Every allocation uses the frozen tilt: weights in
proportion to 0.1 plus the signal, the same buy-and-hold entry (2 January 2026
close) and exit (30 June 2026 close), R100,000, and the same Investec rule
(company signal = mean of the two lines, weight split equally). Rank
percentiles (ties averaged) put every signal on the same scale, so the ranked
allocations have nearly the same set of weights and differ mainly in which
company gets which weight. That keeps concentration comparable. Ties in $S$
(seven zeros) make its ranked weights slightly different, so concentration is
reported for every allocation: maximum weight, sum of squared weights, the
effective number of holdings (its inverse) and active share against neutral.

**Sector-neutral versions.** Each allocation is also built within sectors at
the neutral sector budgets, using the frozen sector-balanced construction.

**Metrics.** Terminal wealth, return, difference from neutral, annualised
volatility and maximum drawdown, as in the frozen run.

## 5. Incremental information (E2)

With 39 companies, only one control is used at a time.

1. **Residual persistence.** For each control $Z$ (volatility, beta, momentum,
   log market cap), regress $S$ on $Z$ across companies by least squares, take
   the residual, convert it to a rank percentile, and build the tilt. The
   difference from neutral, $D_{\text{res}}$, measures whether the part of
   persistence not explained by $Z$ is related to returns.
2. **Cross-sectional regression,** reported descriptively: company return on
   $S$ and $Z$, with HC3 standard errors.
3. **One further specification:** $S$ residualised on sector (sector means
   removed), equivalent to the sector-neutral version.

## 6. Tests and uncertainty

- **Permutation tests** as in the frozen run: two-sided, plus-one, 9,999
  shuffles. For residual persistence, the residual scores are shuffled across
  companies with the control held fixed. Sector-restricted shuffles are run
  for the sector-neutral versions. New seeds: 431 to 436 for the residual
  tests and 437 to 442 for the benchmark allocations, in the order listed above.
- **Block ranges:** synchronised circular blocks of 10 trading days, 5,000
  draws (seed 443), for every allocation's difference from neutral and for
  persistence minus each benchmark.
- **Multiple testing.** The four residual-persistence tests form the family
  for E2, adjusted by Holm's method at 0.05. All other p-values are reported
  unadjusted and descriptively, with the number of tests stated.
- **Wording.** Describe E2 as *consistent with incremental information* only
  if all four Holm-adjusted p-values are below 0.05 with the same sign as the
  frozen $D_+$; as *mixed* if some are; and as *no evidence of incremental
  information* if none are. The caveats of
  [statistical_methods.md](audit_dec2025/statistical_methods.md) apply: the
  p-values may be too small, because scores are clustered and the window is
  single.

## 7. Limitations

- One cross-section of 39 companies and one six-month window. Clustered
  scores reduce the effective sample further, so only large effects can be
  detected, and a null result says little.
- Volatility, beta and return are clustering features, so the scores and the
  controls are related by construction. Residualising may remove part of what
  persistence measures.
- The January to June 2026 window has already been examined, both for
  co-movement and for the frozen portfolio study.
- Momentum over 2025 is dominated by the precious-metals rally, which also
  drives much of the frozen result.
- Benchmark signals inherit the data limits found in the audit; share counts
  affect size.

## 8. Reproducibility

A new script, `research/peer_stability/exploratory.py`, imports the frozen
functions from `portfolio.py` without changing them and writes to a new
folder, `research/peer_stability/exploratory_dec2025/`, with a manifest of
input and output hashes, as the frozen runner does. It reads only the
committed scores, the model inputs and the frozen price snapshot. Results are
kept whatever their direction or significance.

## 9. Not covered

The June 2026 formation. Any idea from this analysis may be applied there only
after the held-out test has run, and only as a separate, labelled exploratory
analysis.
