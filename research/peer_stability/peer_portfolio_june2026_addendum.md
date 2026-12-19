# Addendum: held-out repeat at the June 2026 formation date

**Freeze commit: f8dfa2dfd8622c6d8fd43d00a85c780609e150fb | Freeze date: 19 December 2026 | No July to December 2026 returns examined**

This addendum repeats the experiment in the main design note,
[protocol.md](protocol.md), at the 30 June 2026 formation date. One
hypothetical investment of R100,000 is made after the June 2026 observation
and held until the end of 2026. It is split according to the three appetites
in Prof Gwetu's proposal: neutral (equal weights), risk averse (biased
towards instruments with stable peers) and risk seeking (biased towards
instruments with changing peers). Every rule in the main design note applies
here unless this addendum states a different date, universe or file. If a
rule here appears to conflict with the main design note, the conflict is
reported to the author and resolved before the run. Neither document is
edited silently.

## Why this repeat matters

The December 2025 study is exploratory, because the January to June 2026
returns were already examined for the paper's co-movement analysis. This
repeat is the held-out test. Its scores, weights, statistics, thresholds and
checks are fixed here, before any July to December 2026 return has been
examined and before the December 2025 portfolio results are computed. The
December 2025 results therefore cannot shape this design.

The design is fixed in December 2026, after the return window began on
1 July 2026. Those returns are public, but the author has not examined them.
As in the existing forward co-movement protocol, the evaluation is held out,
not fully prospectively preregistered.

## 1. Stability scores

Use the representative UMAP fit at 31 December 2025 and 30 June 2026. Read
the memberships from the frozen
[partitions file](../comovement/inputs/partitions.csv), grouping
"UMAP (study model)", whose SHA-256 checksum is recorded in the
[co-movement manifest](../comovement/manifest.json). Verify the checksum
before use and cross-check the labels against the
[cluster histories](../../results/longitudinal/umap/cluster_histories.csv).
Do not edit either file.

Each score describes one transition, as in the main design note. Here the
transition is December 2025 to June 2026. Compute the primary persistence
score $S_i$, the retention sensitivity $R_i$ and the aligned-label indicator
exactly as defined there, with $A$ the December 2025 peers and $B$ the
June 2026 peers. Do not use the June 2025 to December 2025 transition in
these scores.

Save and report the score distribution and the peer counts behind each score
before any July to December 2026 price is obtained. The seed sensitivity
uses seeds 42 to 46 from the same partitions file, so no refitting is
needed. Confirm that seed 42 matches the representative fit.

## 2. Investable universe

The 41 securities at 31 December 2025 and the 41 at 30 June 2026 share 40
continuing securities, representing 39 companies. Mondi left the index in
March 2026 and is not part of the June 2026 population. The June 2026 entrant
Pan African Resources (PAN) has no December 2025 history. Exclude it from
all three primary appetites. In the full June 2026 comparison include PAN at
exactly $1/40$ for every appetite and use $G=40$, as the main design note
does for Glencore. Use the June 2026 economic groups and the June 2026
sector labels from the "Sector" grouping of the partitions file. Treat
Investec, unscored companies and the 0.1 offset exactly as in the main
design note.

## 3. Allocations, tests and checks

Apply the main design note without change:

- the three fixed allocations, labelled neutral, risk averse and risk seeking;
- the stochastic illustration with Dirichlet draws (PCG64 seeds 421 and 422);
- the primary test of $D_+$, the risk averse return less the neutral return,
  with the company-level score shuffle (9,999 draws, PCG64 seed 423) and the
  warning that this p-value may be too small;
- the required sector-balanced check with its within-sector shuffle
  (9,999 draws, PCG64 seed 427), reported next to the primary result;
- the block ranges (seed 424, with seeds 425 and 426 for five and twenty
  trading days);
- the mirror identity and its ratio, reported once the scores are final;
- all checks in Section 6 of the main design note, with PAN in place of
  Glencore.

**Decision wording.** Describe the June 2026 result as supported only if the
primary p-value is below 0.05. Describe it as robust to sector only if the
sector-balanced check also gives a p-value below 0.05 with the same sign.
This result is the held-out test of Prof Gwetu's proposal. Report it in
full whatever its sign, including when it disagrees with the December 2025
result.

## 4. Data and execution

1. July to December 2026 prices are not in the repository. Do not download,
   open or compute any of them before 5 January 2027, the earliest execution
   date of the existing reserved evaluation.
2. On or after that date, and only with the author's approval as a new data
   pull, obtain daily prices for the June 2026 securities from the same
   vendor source and symbols as the frozen panel. Save them in a new
   snapshot directory with a SHA-256 manifest before computing any return.
   This addendum may reuse a snapshot made for the existing reserved
   co-movement evaluation, but it does not change that protocol, its code
   or its outputs.
3. Use the first JSE trading close in July 2026 as the common entry and the
   last JSE trading close of 2026 as the exit. Exclude the move from the
   30 June 2026 close to the entry close.
4. Apply the data checks and the 40% rule of the main design note. The
   existing co-movement script treats absolute daily moves above 40% as
   missing values. List any such moves in the July to December 2026 panel,
   state how that script treats them, and stop and report if the two
   treatments differ for any move.
5. The runner must refuse to evaluate this formation date before
   5 January 2027. Its scores and weights may be computed and saved before
   then, because they use no returns. Write the results to a new directory,
   `research/peer_stability/run_jun2026`, with the outputs and manifest
   listed in the main design note. Refuse to overwrite an existing output.

## 5. Changes after the freeze

Any later change to this addendum is made in a new, dated commit that says
what changed, why, and whether any July to December 2026 return had been
seen at the time. Results produced under a changed rule are labelled
exploratory. The paper's existing forward co-movement protocol and its
held-out evaluation remain unchanged.
