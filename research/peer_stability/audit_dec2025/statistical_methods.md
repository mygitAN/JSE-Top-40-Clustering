# How the December 2025 tests work

**Written 19 December 2026, after the December 2025 results. It explains the
frozen methods; it does not change them.**

This note describes the statistics in [../portfolio.py](../portfolio.py) as
they were run for [../run_dec2025](../run_dec2025), following the frozen design
in [../protocol.md](../protocol.md). Symbols: $G$ companies in the investable
universe, $m$ of them scored, score $s_i$ in $[0,1]$, mean score $\bar s$ over
scored companies, and $r_i$ each company's buy-and-hold return from the
2 January 2026 close to the 30 June 2026 close. In the December 2025 study
$G = m = 39$ and $\bar s = 0.3385$.

## 1. What the primary statistic measures

The neutral portfolio gives each company $1/G$. The risk averse portfolio
shares the scored companies' budget $m/G$ in proportion to $0.1 + s_i$, so

$$
w^{A}_i - w^{N}_i = \frac{1}{G}\,\frac{s_i - \bar s}{0.1 + \bar s}.
$$

Initial weights are held without rebalancing, so the portfolio's return over
the window is the weighted sum of company returns. The primary statistic is
therefore

$$
D_+ = R_A - R_N = \frac{m}{G}\,\frac{\operatorname{cov}_m(s, r)}{0.1 + \bar s},
$$

where $\operatorname{cov}_m$ is the covariance across the $m$ scored companies
(dividing by $m$). In words: $D_+$ is a rescaled cross-sectional covariance
between stability scores and six-month returns, computed once, over 39
companies. This identity reproduces the reported $D_+ = 0.0334840$ to 13
decimal places from `attribution.csv` and `scores.csv`.

## 2. Mirror identity

The risk seeking portfolio weights scored companies by $1.1 - s_i$, which
gives $w^{S}_i - w^{N}_i = -\frac{1}{G}(s_i - \bar s)/(1.1 - \bar s)$. Hence

$$
D_- = -\,\frac{0.1 + \bar s}{1.1 - \bar s}\,D_+ ,
$$

exactly, for any set of returns. With $\bar s = 0.3385$ the ratio is 0.5758,
and the run reproduces the identity to $10^{-16}$.

Consequences:

- $D_-$ carries no information beyond $D_+$. Shuffling scores leaves
  $\bar s$ unchanged, so a permutation test of $D_-$ would give exactly the
  same p-value, and every bootstrap draw obeys the same identity.
- The three portfolios are one stability signal held at two strengths with
  opposite signs, not three experiments.
- Volatility and drawdown are not linear in the weights, so the identity does
  not force their ordering. The observed ordering (risk averse lowest, risk
  seeking highest) is additional description. It is not independent of the
  score, though: if high-score companies were also low-volatility companies,
  the ordering would follow from that. The exploratory design examines this.

## 3. Primary test: two-sided permutation with the plus-one correction

**Null hypothesis.** Scores carry no information about the companies'
returns over the window. Under this null, given the realised returns, any
assignment of the observed scores to the scored companies is equally likely.

**Procedure.** Draw 9,999 random permutations of the scores among the 39
scored companies (generator PCG64, seed 423). For each, rebuild the risk
averse weights and compute $D_+^*$. The p-value is

$$
p = \frac{1 + \#\{\,|D_+^*| \ge |D_+|\,\}}{9999 + 1}.
$$

- **Two-sided.** The design did not fix a direction: a negative relation
  would have been reported the same way. Absolute values compare the size of
  the difference in either direction.
- **Plus one.** The observed assignment is itself one of the possible
  permutations, so it is counted. This makes the Monte Carlo p-value valid
  and never zero, with smallest value 1/10,000 (Phipson and Smyth, 2010).
  Ties within $10^{-12}$ are counted as at least as extreme.
- **Monte Carlo error** at $p = 0.095$ is about $\sqrt{p(1-p)/10^4} \approx
  0.003$, too small to change the decision.

**What the shuffle keeps.** Each company's realised return over the whole
window, and with it every dependence between returns over time and across
companies; the set of score values, including the seven zeros; the neutral
weights. **What it breaks.** Only the link between a score and its company.

**Required sector check.** The same test with scores shuffled only within
each sector (seed 427), applied to the sector-balanced statistic, in which
each sector keeps its neutral budget. Its null is that, within sectors,
scores carry no information about returns.

**Result.** $p = 0.0951$ for $D_+$ and $p = 0.0815$ for the sector check.
Under the decision rule fixed in advance (supported only if $p < 0.05$), the
difference is **not supported**.

## 4. When the permutation p-value may be too small

The test is exact only if scores are exchangeable across companies under the
null. Several features of this study work against that, and all of them make
the p-value smaller than it should be:

1. **Scores are clustered.** Members of the same cluster share peer sets, so
   their scores are related: a group that stayed together gives all its
   members high scores. Returns are also shared within such groups, through
   sector and commodity exposure. The covariance in Section 1 then rests on a
   few groups rather than 39 independent companies. A free shuffle scatters
   group members' scores independently and so understates how large the
   covariance can be by chance. The sector-restricted shuffle keeps scores
   within sectors but not within clusters, which cross sectors, so it only
   partly addresses this.
2. **One window, one common shock.** All 39 returns come from the same six
   months. A single shock to one group, such as the precious-metals rally,
   can dominate the covariance. The test conditions on that path and says
   nothing about other periods.
3. **Hindsight in the design.** The score and the portfolio rules were set
   after the paper had examined the same window for co-movement. Choices made
   with knowledge of related results act like multiple tries that the test
   does not count.
4. **Alternative definitions.** Retention, the aligned label and seed-averaged
   scores were reported as sensitivity checks, not tested. They are not used
   to claim significance, so no multiplicity adjustment applies to the
   primary test, but they show the result depends on the definition.

None of these makes the p-value too large, so $p = 0.095$ is best read as an
optimistic figure for an effect that already fails the threshold.

## 5. Synchronised circular block bootstrap

**Procedure.** Keep each portfolio's entry weights fixed. Resample the 124
daily return dates in blocks of 10 consecutive trading days, wrapping from
the end of the window to the start (circular), until the original length is
filled. Use the **same** resampled dates for every security and portfolio
(synchronised), compound each security's resampled returns, and apply the
fixed weights. Repeat 5,000 times (seed 424) and take the 2.5th and 97.5th
percentiles of each difference. Blocks of 5 and 20 days (seeds 425 and 426)
are sensitivity checks; 10 days is the pre-specified primary length.

**What it keeps.** Dependence across companies on each day, and dependence
over time within each block.

**Assumptions.** Daily returns behave alike throughout the window; dependence
over time lasts less than about one block; 124 days give only about 12
blocks, and percentile intervals from so few blocks tend to be too narrow.

## 6. Why the two procedures answer different questions

| | Permutation test | Block bootstrap |
| --- | --- | --- |
| Holds fixed | The realised return path | The score-based weights |
| Varies | Which company receives which score | Which trading days occur |
| Question | Would a random assignment of the same scores have done as well on this path? | Over other six-month paths like this one, how variable is this portfolio's advantage? |
| Speaks to | Whether the scores carry information | How steady the realised advantage was |

A tilt can show a steady advantage over the days of the window, and so a
bootstrap interval that excludes zero, without the tilt being informed by the
scores. If a random allocation happened to overweight companies that rose
steadily, the bootstrap would give that random allocation a narrow interval
above zero too, because it resamples the days, not the allocation. The
permutation test asks how often that kind of luck occurs. So the 20-day
interval excluding zero and $p = 0.095$ do not conflict. They measure
different things, and only the permutation test addresses whether the scores
predict returns. The 10-day interval, which includes zero, is the
pre-specified one, and the 20-day result cannot replace it after the fact.

## 7. Dirichlet allocations

Prof Gwetu's stochastic bias is implemented as 10,000 random allocations per
appetite, drawn from a Dirichlet distribution centred on the tilt's target
weights (concentration 10 per scored company; seeds 421 and 422). They show
how much the outcome depends on the exact weights on this one return path.
They are not a test, and the share of draws ahead of neutral is not a
p-value.

## Reference

Phipson, B. and Smyth, G. K. (2010). Permutation p-values should never be
zero: calculating exact p-values when permutations are randomly drawn.
*Statistical Applications in Genetics and Molecular Biology*, 9(1), Article 39.
