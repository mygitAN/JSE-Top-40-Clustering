"""Peer-stability portfolio proof of concept (Prof Gwetu's Section 4.12 design).

Implements research/peer_stability/protocol.md and, for the 30 June 2026
formation, peer_portfolio_june2026_addendum.md. One hypothetical investment of
R100,000 is split three ways at a formation date and held, unrebalanced, to
the end of the following six-month window:

    neutral       equal company weights
    risk averse   biased towards companies whose peers persisted
    risk seeking  biased towards companies whose peers changed

The work runs in three stages so that no return is read before it is needed:

    scores     stability scores, their distribution and the weights. Reads no prices.
    datacheck  price-panel checks and the list of daily moves above 40%.
               Computes no portfolio outcome.
    run        the full comparison. Saves scores and weights before loading prices.

Run from the repository root, for example:

    .venv/Scripts/python.exe -m research.peer_stability.portfolio \
        --stage scores --formation 2025-12-31 --output research/peer_stability/scores_dec2025

Every stage writes to a new directory and refuses to overwrite one that exists.
"""

import argparse
import hashlib
import json
import platform
import sys
from datetime import date
from pathlib import Path

import numpy as np
import pandas as pd

from research.peer_stability import scores as peer

ROOT = Path(__file__).resolve().parents[2]
HISTORIES = ROOT / 'results/longitudinal/umap/cluster_histories.csv'
PARTITIONS = ROOT / 'research/comovement/inputs/partitions.csv'
PARTITIONS_MANIFEST = ROOT / 'research/comovement/manifest.json'
COHORTS = ROOT / 'validation/forward_comovement/data/cohorts.csv'
FROZEN_PRICES = ROOT / 'validation/forward_comovement/data/prices.csv'
SNAPSHOT_MANIFEST = ROOT / 'validation/forward_comovement/data/manifest.json'
DESIGN_FILES = [ROOT / 'research/peer_stability/protocol.md',
                ROOT / 'research/peer_stability/peer_portfolio_june2026_addendum.md']

# Each formation date scores the transition from the previous observation date
# and is evaluated over the six months that follow. The June 2026 window is
# held out: it may not be evaluated before the date fixed in the addendum.
FORMATIONS = {
    '2025-12-31': dict(earlier='2025-06-30', window_end='2026-06-30', not_before=None),
    '2026-06-30': dict(earlier='2025-12-31', window_end='2026-12-31',
                       not_before=date(2027, 1, 5)),
}

CAPITAL = 100_000.0          # rand; changes rand levels, never percentage returns
OFFSET = 0.1                 # keeps every scored company invested; caps the tilt at 11 to 1
MOVE_LIMIT = 0.40            # absolute daily move that must be checked by hand
PERMUTATIONS = 9_999         # plus the observed allocation gives 10,000
DIRICHLET_DRAWS = 10_000
DIRICHLET_UNITS = 10         # concentration per company at equal weights
BOOTSTRAP_DRAWS = 5_000
BLOCK = 10                   # trading days, as in the earlier forward validation
COSTS = (0.0010, 0.0025)     # illustrative cost per side, applied at entry and exit
SEEDS = dict(dirichlet_risk_averse=421, dirichlet_risk_seeking=422, primary_shuffle=423,
             bootstrap=424, bootstrap_5=425, bootstrap_20=426, sector_shuffle=427)
APPETITES = ('neutral', 'risk_averse', 'risk_seeking')
SCORE_COLUMNS = dict(primary='score', retention='retention', aligned_label='label_same',
                     seed_mean='score_seed_mean', no_investec_pair='score_no_investec_pair')

# Investec Limited and Investec plc are two listings of one company. They share
# one company budget, split equally between the two securities.
COMPANY = {'INL': 'INVESTEC', 'INP': 'INVESTEC'}


# ---------------------------------------------------------------- inputs

def sha256(path: Path) -> str:
    """Return the SHA-256 digest of a file, used to prove which inputs were read."""
    return hashlib.sha256(Path(path).read_bytes()).hexdigest()


def verify(path: Path, manifest: Path, *keys: str) -> None:
    """Stop unless ``path`` still matches the checksum recorded in a frozen manifest."""
    expected = json.loads(Path(manifest).read_text(encoding='utf-8'))
    for key in keys:
        expected = expected[key]
    if sha256(path) != expected:
        raise SystemExit(f'{path} no longer matches its frozen checksum in {manifest}')


def _labels(partitions: pd.DataFrame, when: str, grouping: str) -> pd.Series:
    """Labels of one grouping at one date from the frozen partitions file."""
    rows = partitions[(partitions.formation_date == when) & (partitions.grouping == grouping)]
    if rows.empty or rows.ticker.duplicated().any():
        raise SystemExit(f'Missing or duplicated {grouping} labels at {when}')
    return rows.set_index('ticker').label


def _partition(labels: pd.Series) -> frozenset:
    """The grouping as a set of member sets, so label numbering cannot matter."""
    return frozenset(frozenset(group.index) for _, group in labels.groupby(labels))


def _seed_mean(partitions: pd.DataFrame, earlier: str, later: str) -> pd.DataFrame:
    """Average the primary score over the five saved UMAP seeds.

    Peer sets are formed within one fit and one date, so no cross-seed label
    alignment is needed. A seed where a security's score is undefined (no
    peers at either date) is left out of its average; the count is kept.
    """
    values = {}
    for seed in range(42, 47):
        old = _labels(partitions, earlier, f'UMAP seed {seed}')
        new = _labels(partitions, later, f'UMAP seed {seed}')
        common = {t: (old[t], new[t]) for t in old.index.intersection(new.index)}
        values[seed] = {r['ticker']: r['peer_stability_score'] for r in peer.peer_scores(common)}
    table = pd.DataFrame(values, dtype=float)
    return pd.DataFrame({'score_seed_mean': table.mean(axis=1),
                         'seeds_defined': table.notna().sum(axis=1)})


def build_universe(formation: str) -> pd.DataFrame:
    """One row per security in the formation population, with its scores.

    Reads cluster memberships and sector labels only. Checks the frozen
    partitions file against its checksum, the representative fit against the
    cluster histories, and seed 42 against the representative fit.
    """
    earlier = FORMATIONS[formation]['earlier']
    verify(PARTITIONS, PARTITIONS_MANIFEST, 'files_sha256', 'inputs/partitions.csv')
    parts = pd.read_csv(PARTITIONS, dtype=str)
    histories = pd.read_csv(HISTORIES, dtype=str).set_index('ticker')

    for when in (earlier, formation):
        representative = _labels(parts, when, 'UMAP (study model)')
        saved = histories[when].dropna()
        if _partition(saved) != _partition(representative):
            raise SystemExit(f'Cluster histories and frozen partitions disagree at {when}')
        if _partition(_labels(parts, when, 'UMAP seed 42')) != _partition(representative):
            raise SystemExit(f'Seed 42 does not reproduce the representative fit at {when}')

    def score_records(**kwargs) -> pd.DataFrame:
        with HISTORIES.open(encoding='utf-8-sig', newline='') as history:
            return pd.DataFrame(peer.stability_scores(
                history, earlier=earlier, later=formation, **kwargs)).set_index('ticker')

    main = score_records()
    no_pair = score_records(exclude_investec_pair=True)
    population = _labels(parts, formation, 'UMAP (study model)').index
    universe = pd.DataFrame(index=population.sort_values())
    universe.index.name = 'ticker'
    universe['company'] = [COMPANY.get(t, t) for t in universe.index]
    universe['sector'] = _labels(parts, formation, 'Sector')
    universe['continuing'] = universe.index.isin(main.index)
    universe = universe.join(main.rename(columns={'peer_stability_score': 'score',
                                                  'peer_retention': 'retention'}))
    universe['label_same'] = universe['same_group_label'].map({True: 1.0, False: 0.0})
    universe['score_no_investec_pair'] = no_pair['peer_stability_score']
    universe = universe.join(_seed_mean(parts, earlier, formation))
    _check_cohorts(universe, formation, earlier, histories)
    return universe


def _check_cohorts(universe: pd.DataFrame, formation: str, earlier: str,
                   histories: pd.DataFrame) -> None:
    """Cross-check sectors, companies and labels against the frozen 2025 cohorts.

    The cohorts snapshot only covers the two 2025 dates, so the June 2026
    formation is checked against the partitions file alone.
    """
    if formation != '2025-12-31':
        return
    verify(COHORTS, SNAPSHOT_MANIFEST, 'snapshot_sha256', 'cohorts.csv')
    cohorts = pd.read_csv(COHORTS, dtype=str)
    for when in (earlier, formation):
        rows = cohorts[cohorts.decision_date == when].set_index('ticker')
        aligned = histories[when].dropna().astype(float).astype(int).astype(str)
        if not rows.cluster.sort_index().equals(aligned.reindex(rows.index).sort_index()):
            raise SystemExit(f'Aligned labels differ from the frozen cohorts at {when}')
        if _partition(rows.raw_cluster) != _partition(aligned):
            raise SystemExit(f'Original group identifiers disagree with the cohorts at {when}')
    rows = cohorts[cohorts.decision_date == formation].set_index('ticker')
    if not rows.sector_label.equals(universe.sector.reindex(rows.index)):
        raise SystemExit('Sector labels differ from the frozen cohorts')
    if not rows.economic_group.equals(universe.company.reindex(rows.index)):
        raise SystemExit('Company groups differ from the frozen cohorts')


def score_summary(universe: pd.DataFrame) -> pd.DataFrame:
    """Distribution of the primary score, recorded before any return is read."""
    scored = universe.loc[universe.continuing, 'score']
    companies = company_scores(universe[universe.continuing], 'score').dropna()
    mean = companies.mean()
    rows = {
        'continuing securities': int(universe.continuing.sum()),
        'scored securities': int(scored.notna().sum()),
        'undefined scores': int(scored.isna().sum()),
        'distinct score values': int(scored.dropna().round(12).nunique()),
        'zero scores': int((scored == 0).sum()),
        'scored companies': len(companies),
        'mean company score': mean,
        # The fixed ratio linking the two tilts (protocol Section 5).
        'mirror ratio (0.1 + mean) / (1.1 - mean)': (OFFSET + mean) / (1 + OFFSET - mean),
        'entrants': ', '.join(universe.index[~universe.continuing]),
    }
    return pd.DataFrame({'metric': list(rows), 'value': list(rows.values())})


# --------------------------------------------------------------- weights

def company_scores(universe: pd.DataFrame, column: str) -> pd.Series:
    """One score per company: the mean of its listings, or missing if any is missing.

    Securities that are not continuing (index entrants) have no score, so
    their company is unscored and keeps its equal weight.
    """
    frame = universe.assign(value=universe[column].where(universe.continuing))
    grouped = frame.groupby('company')['value']
    return grouped.mean().where(grouped.count() == grouped.size()).sort_index()


def tilt(scores: pd.Series, appetite: str) -> pd.Series:
    """Company weights for one appetite (protocol Section 2).

    Unscored companies keep 1/G. The scored companies share the remaining
    m/G in proportion to 0.1 + s (risk averse) or 1.1 - s (risk seeking).
    With fewer than two scored companies, or identical scores, there is no
    contrast and every appetite is neutral.
    """
    G = len(scores)
    weights = pd.Series(1.0 / G, index=scores.index)
    scored = scores.dropna()
    if appetite == 'neutral' or len(scored) < 2 or scored.nunique() == 1:
        return weights
    raw = OFFSET + scored if appetite == 'risk_averse' else (1 + OFFSET) - scored
    weights[scored.index] = (len(scored) / G) * raw / raw.sum()
    return weights


def sector_balanced(scores: pd.Series, sectors: pd.Series, appetite: str) -> pd.Series:
    """Apply the tilt within each sector, holding every sector at its neutral budget.

    Each sector of n companies keeps n/G. Calling ``tilt`` on the sector alone
    gives weights summing to one, with unscored companies at 1/n, so scaling
    by n/G restores 1/G for unscored companies and the neutral sector budget.
    """
    G = len(scores)
    parts = [tilt(scores[members], appetite) * len(members) / G
             for _, members in sectors.groupby(sectors).groups.items()]
    return pd.concat(parts).reindex(scores.index)


def split_to_securities(company_weights: pd.Series, universe: pd.DataFrame) -> pd.Series:
    """Split each company's weight equally between its listed securities."""
    lines = universe.groupby('company').size()
    return universe.company.map(company_weights / lines)


def company_returns(holding: pd.Series, universe: pd.DataFrame) -> pd.Series:
    """Company holding-period return: the mean of its listings' returns.

    Because each company's weight is split equally between its listings,
    portfolio return = sum over companies of weight times this mean.
    """
    return holding.groupby(universe.company).mean().sort_index()


# ---------------------------------------------------------- measurements

def wealth_path(relative: pd.DataFrame, weights: pd.Series) -> pd.Series:
    """Daily wealth of a buy-and-hold portfolio: R100,000 times weighted relative prices.

    ``relative`` holds each security's price divided by its entry price, so
    holdings drift with prices and are never rebalanced.
    """
    return CAPITAL * relative[weights.index].to_numpy() @ weights.to_numpy()


def max_drawdown(path: np.ndarray) -> np.ndarray:
    """Largest fall from a running peak, entry included. Works on columns of paths."""
    path = np.asarray(path, dtype=float)
    return np.max(1 - path / np.maximum.accumulate(path, axis=0), axis=0)


def annual_volatility(path: np.ndarray) -> float:
    """Sample standard deviation of daily wealth returns times the square root of 252."""
    path = np.asarray(path, dtype=float)
    return float(np.std(path[1:] / path[:-1] - 1, ddof=1) * np.sqrt(252))


def permutation_p(observed: float, null: np.ndarray) -> float:
    """Two-sided plus-one p-value (Phipson and Smyth 2010), counting ties.

    The tiny tolerance stops floating-point noise from splitting genuine ties,
    such as a shuffle that reproduces the observed allocation.
    """
    extreme = np.abs(null) >= abs(observed) - 1e-12
    return float((1 + extreme.sum()) / (len(null) + 1))


def shuffle_null(scores: pd.Series, returns: pd.Series, weigh, rng: np.random.Generator,
                 draws: int, sectors: pd.Series | None = None) -> np.ndarray:
    """Return differences over neutral after shuffling scores among scored companies.

    ``weigh`` turns a score series into company weights. With ``sectors``
    given, scores only move within their own sector (the sector-balanced
    null); otherwise they move across all scored companies (the primary null).
    Return paths, unscored companies and the set of scores stay fixed.
    """
    scored = scores.dropna().index
    pools = [scored] if sectors is None else [
        scored.intersection(members) for _, members in sectors.groupby(sectors).groups.items()]
    neutral = tilt(scores, 'neutral')
    values = scores.copy()
    out = np.empty(draws)
    for k in range(draws):
        for pool in pools:
            values[pool] = rng.permutation(scores[pool].to_numpy())
        out[k] = float((weigh(values) - neutral) @ returns)
    return out


def block_indices(length: int, block: int, rng: np.random.Generator) -> np.ndarray:
    """Circular block resampling (Politis and Romano): wrap at the end, truncate to length."""
    starts = rng.integers(0, length, size=-(-length // block))
    return ((starts[:, None] + np.arange(block)) % length).ravel()[:length]


def bootstrap_terminal(daily: np.ndarray, weights: np.ndarray, draws: int, block: int,
                       seed: int) -> np.ndarray:
    """Terminal returns of fixed allocations on resampled trading days.

    ``daily`` is trading days by securities; ``weights`` is securities by
    portfolios. The same blocks are used for every security and portfolio,
    preserving dependence between them.
    """
    rng = np.random.Generator(np.random.PCG64(seed))
    out = np.empty((draws, weights.shape[1]))
    for k in range(draws):
        gross = np.prod(1 + daily[block_indices(len(daily), block, rng)], axis=0)
        out[k] = gross @ weights - 1
    return out


def dirichlet_weights(scores: pd.Series, appetite: str, seed: int, draws: int) -> np.ndarray:
    """Random company allocations centred on one tilt (Prof Gwetu's stochastic bias).

    Draws Dirichlet(10 m p) over the scored companies, where p is the tilt's
    target allocation among them, then rescales to their m/G budget. Unscored
    companies stay at 1/G. Returns draws by companies, companies sorted.
    """
    target = tilt(scores, appetite)
    scored = scores.dropna().index
    share = target[scored].sum()
    rng = np.random.Generator(np.random.PCG64(seed))
    sample = rng.dirichlet((DIRICHLET_UNITS * len(scored) * target[scored] / share).to_numpy(),
                           size=draws)
    out = np.tile(target.to_numpy(), (draws, 1))
    out[:, target.index.get_indexer(scored)] = sample * share
    return out


# ------------------------------------------------------------------ prices

def load_prices(path: Path, tickers: list[str], formation: str) -> dict:
    """Load and check the price panel for one evaluation window.

    Entry is the first trading close after the formation date; exit is the
    last close on or before the window end. Checks unique keys, a complete
    common calendar, positive finite prices and coverage to the window end.
    Lists every absolute daily move above 40% and the days on which the
    adjusted series changes relative to the close (evidence of dividend
    adjustment). Raises SystemExit on any failed check.
    """
    end = FORMATIONS[formation]['window_end']
    raw = pd.read_csv(path, dtype={'symbol': str, 'date': str})
    if raw.duplicated(['date', 'symbol']).any():
        raise SystemExit('Repeated date and symbol rows in the price panel')
    symbols = [f'{t}.JO' for t in tickers]
    raw = raw[raw.symbol.isin(symbols) & (raw.date > formation) & (raw.date <= end)]
    series = {kind: raw.pivot(index='date', columns='symbol', values=kind)
              .reindex(columns=symbols) for kind in ('adjusted_close', 'close')}
    for kind, panel in series.items():
        if panel.empty or panel.isna().any().any():
            missing = panel.columns[panel.isna().any()].tolist() if not panel.empty else symbols
            raise SystemExit(f'Incomplete {kind} calendar for {missing}')
        values = panel.to_numpy(dtype=float)
        if not np.isfinite(values).all() or (values <= 0).any():
            raise SystemExit(f'Non-positive or non-finite {kind} prices')
    entry, exit_ = series['adjusted_close'].index[[0, -1]]
    if (pd.Timestamp(end) - pd.Timestamp(exit_)).days > 7:
        raise SystemExit(f'Price panel stops at {exit_}, before the window end {end}')
    moves = [dict(series=kind, ticker=s[:-3], date=d, move=m)
             for kind, panel in series.items()
             for (d, s), m in panel.pct_change().iloc[1:].stack().items() if abs(m) > MOVE_LIMIT]
    ratio = series['adjusted_close'] / series['close']
    steps = (ratio.pct_change().abs() > 1e-6).iloc[1:].sum()
    rename = {s: s[:-3] for s in symbols}
    return dict(adjusted=series['adjusted_close'].rename(columns=rename),
                close=series['close'].rename(columns=rename), entry=entry, exit=exit_,
                moves=pd.DataFrame(moves, columns=['series', 'ticker', 'date', 'move']),
                adjustment_steps=steps.rename(index=rename))


# ---------------------------------------------------------------- analysis

def appetite_table(scores: pd.Series, sectors: pd.Series) -> pd.DataFrame:
    """Company weights for the three appetites and the sector-balanced risk averse check."""
    table = pd.DataFrame({a: tilt(scores, a) for a in APPETITES})
    table['sector_balanced_risk_averse'] = sector_balanced(scores, sectors, 'risk_averse')
    return table


def compare(universe: pd.DataFrame, relative: pd.DataFrame, column: str = 'score') -> dict:
    """Terminal returns of the three appetites and the two differences over neutral."""
    scores = company_scores(universe, column)
    holding = company_returns(relative.iloc[-1][universe.index] - 1, universe)
    result = {a: float(tilt(scores, a) @ holding) for a in APPETITES}
    result['d_plus'] = result['risk_averse'] - result['neutral']
    result['d_minus'] = result['risk_seeking'] - result['neutral']
    return result


def analyse(universe: pd.DataFrame, prices: dict, output: Path) -> None:
    """Run every pre-specified comparison and write the result files.

    ``universe`` holds the primary investable securities (continuing only),
    ``prices`` comes from ``load_prices`` for every formation security.
    """
    full = universe
    universe = universe[universe.continuing]
    relative = prices['adjusted'] / prices['adjusted'].iloc[0]
    daily = prices['adjusted'].pct_change().iloc[1:]
    scores = company_scores(universe, 'score')
    sectors = universe.groupby('company').sector.first().sort_index()
    holding = company_returns(relative.iloc[-1][universe.index] - 1, universe)

    # Fixed allocations, wealth paths and risk measures.
    weights = appetite_table(scores, sectors)
    securities = weights.apply(split_to_securities, universe=universe)
    wealth = pd.DataFrame({p: wealth_path(relative, securities[p]) for p in weights},
                          index=relative.index)
    outcomes = pd.DataFrame([dict(
        portfolio=p, terminal_wealth=wealth[p].iloc[-1], rand_gain=wealth[p].iloc[-1] - CAPITAL,
        holding_return=wealth[p].iloc[-1] / CAPITAL - 1,
        annualised_volatility=annual_volatility(wealth[p]),
        max_drawdown=float(max_drawdown(wealth[p].to_numpy())),
        max_company_weight=weights[p].max(), sum_squared_company_weights=(weights[p] ** 2).sum(),
        entry_turnover=CAPITAL, exit_turnover=wealth[p].iloc[-1]) for p in weights])

    # Contrasts, the mirror identity and the two pre-specified tests.
    terminal = outcomes.set_index('portfolio').holding_return
    d_plus = terminal.risk_averse - terminal.neutral
    d_minus = terminal.risk_seeking - terminal.neutral
    d_sector = terminal.sector_balanced_risk_averse - terminal.neutral
    mean = scores.dropna().mean()
    ratio = (OFFSET + mean) / (1 + OFFSET - mean)
    primary_null = shuffle_null(scores, holding, lambda s: tilt(s, 'risk_averse'),
                                np.random.Generator(np.random.PCG64(SEEDS['primary_shuffle'])),
                                PERMUTATIONS)
    sector_null = shuffle_null(scores, holding, lambda s: sector_balanced(s, sectors, 'risk_averse'),
                               np.random.Generator(np.random.PCG64(SEEDS['sector_shuffle'])),
                               PERMUTATIONS, sectors=sectors)
    matrix = securities[list(APPETITES)].to_numpy()
    boot = bootstrap_terminal(daily[universe.index].to_numpy(), matrix, BOOTSTRAP_DRAWS,
                              BLOCK, SEEDS['bootstrap'])
    pairs = dict(d_plus=(1, 0), d_minus=(2, 0), risk_averse_minus_risk_seeking=(1, 2))
    contrasts = [dict(quantity='d_plus', value=d_plus, p_value=permutation_p(d_plus, primary_null)),
                 dict(quantity='d_minus', value=d_minus),
                 dict(quantity='risk_averse_minus_risk_seeking',
                      value=terminal.risk_averse - terminal.risk_seeking),
                 dict(quantity='sector_balanced_d', value=d_sector,
                      p_value=permutation_p(d_sector, sector_null)),
                 dict(quantity='mirror_ratio', value=ratio),
                 dict(quantity='mirror_identity_residual', value=d_minus + ratio * d_plus)]
    for row in contrasts:
        if row['quantity'] in pairs:
            a, b = pairs[row['quantity']]
            row['lower_2_5'], row['upper_97_5'] = np.percentile(boot[:, a] - boot[:, b], [2.5, 97.5])

    # Attribution of the two differences by company and by sector.
    attribution = pd.DataFrame({'sector': sectors, 'holding_return': holding})
    for p in weights:
        attribution[f'weight_{p}'] = weights[p]
    attribution['contribution_d_plus'] = (weights.risk_averse - weights.neutral) * holding
    attribution['contribution_d_minus'] = (weights.risk_seeking - weights.neutral) * holding
    numeric = attribution.drop(columns=['sector', 'holding_return'])
    by_sector = numeric.groupby(attribution.sector).sum().rename(index=lambda s: f'sector: {s}')
    attribution = pd.concat([attribution, by_sector])

    # Prof Gwetu's stochastic bias: Dirichlet allocations around each tilt.
    draws = []
    for appetite in ('risk_averse', 'risk_seeking'):
        company_draws = dirichlet_weights(scores, appetite, SEEDS[f'dirichlet_{appetite}'],
                                          DIRICHLET_DRAWS)
        lines = universe.groupby('company').size().reindex(scores.index).to_numpy()
        member = (universe.company.to_numpy()[:, None] == scores.index.to_numpy()[None, :])
        security_draws = company_draws @ (member / lines).T
        paths = CAPITAL * relative[universe.index].to_numpy() @ security_draws.T
        draws.append(pd.DataFrame(dict(
            appetite=appetite, draw=np.arange(DIRICHLET_DRAWS), terminal_wealth=paths[-1],
            max_drawdown=max_drawdown(paths),
            excess_over_neutral=paths[-1] / CAPITAL - 1 - terminal.neutral)))
    draws = pd.concat(draws, ignore_index=True)
    summary = draws.groupby('appetite').agg(
        median_terminal_wealth=('terminal_wealth', 'median'),
        p5_terminal_wealth=('terminal_wealth', lambda x: x.quantile(0.05)),
        p95_terminal_wealth=('terminal_wealth', lambda x: x.quantile(0.95)),
        median_max_drawdown=('max_drawdown', 'median'),
        p5_max_drawdown=('max_drawdown', lambda x: x.quantile(0.05)),
        p95_max_drawdown=('max_drawdown', lambda x: x.quantile(0.95)),
        median_excess=('excess_over_neutral', 'median'),
        p5_excess=('excess_over_neutral', lambda x: x.quantile(0.05)),
        p95_excess=('excess_over_neutral', lambda x: x.quantile(0.95)),
        fraction_ahead_of_neutral=('excess_over_neutral', lambda x: (x > 0).mean()))

    sensitivity = sensitivities(full, universe, prices, relative, daily, matrix)

    files = dict(weights=securities.assign(company=universe.company, sector=universe.sector),
                 daily_returns=daily, wealth=wealth, outcomes=outcomes.set_index('portfolio'),
                 contrasts=pd.DataFrame(contrasts).set_index('quantity'), attribution=attribution,
                 allocation_draws=draws.set_index(['appetite', 'draw']),
                 allocation_summary=summary, sensitivity=sensitivity)
    for name, frame in files.items():
        frame.to_csv(output / f'{name}.csv')


def sensitivities(full: pd.DataFrame, universe: pd.DataFrame, prices: dict,
                  relative: pd.DataFrame, daily: pd.DataFrame, matrix: np.ndarray) -> pd.DataFrame:
    """One-at-a-time checks from protocol Section 6. No significance claims."""
    rows = []

    def add(check, result):
        rows.extend(dict(check=check, quantity=k, value=v) for k, v in result.items())

    for name, column in SCORE_COLUMNS.items():
        if name != 'primary':
            add(f'score: {name}', compare(universe, relative, column))
    add('full universe, entrant neutral', compare(full, relative))
    close = prices['close'] / prices['close'].iloc[0]
    add('price-only returns', compare(universe, close))
    for company in sorted(universe.company.unique()):
        add(f'leave out {company}', compare(universe[universe.company != company], relative))
    base = compare(universe, relative)
    for cost in COSTS:
        factor = (1 - cost) ** 2
        add(f'costs {cost * 1e4:.0f} bp per side',
            {a: factor * (1 + base[a]) - 1 for a in APPETITES})
    for block, seed in ((5, 'bootstrap_5'), (20, 'bootstrap_20')):
        boot = bootstrap_terminal(daily[universe.index].to_numpy(), matrix, BOOTSTRAP_DRAWS,
                                  block, SEEDS[seed])
        low, high = np.percentile(boot[:, 1] - boot[:, 0], [2.5, 97.5])
        add(f'block of {block} trading days', dict(d_plus_lower_2_5=low, d_plus_upper_97_5=high))
    return pd.DataFrame(rows).set_index(['check', 'quantity'])


# ------------------------------------------------------------------ stages

def new_directory(path: Path) -> Path:
    """Create the output directory, refusing to overwrite earlier evidence."""
    if path.exists():
        raise SystemExit(f'{path} already exists; choose a new output directory')
    path.mkdir(parents=True)
    return path


def guard(formation: str, today: date | None = None) -> None:
    """Refuse to read returns for a held-out window before its fixed date."""
    not_before = FORMATIONS[formation]['not_before']
    if not_before and (today or date.today()) < not_before:
        raise SystemExit(f'The {formation} window may not be evaluated before {not_before}')


def write_scores(universe: pd.DataFrame, output: Path) -> None:
    """Save scores, their distribution and the weights. Uses no prices."""
    universe.to_csv(output / 'scores.csv')
    score_summary(universe).to_csv(output / 'score_summary.csv', index=False)
    primary = universe[universe.continuing]
    scores = company_scores(primary, 'score')
    sectors = primary.groupby('company').sector.first().sort_index()
    table = appetite_table(scores, sectors)
    table.insert(0, 'company_score', scores)
    table.to_csv(output / 'company_weights.csv')


def _display(path: Path) -> str:
    """Repository-relative path where possible, so manifests hold no personal paths."""
    path = Path(path).resolve()
    return path.relative_to(ROOT).as_posix() if path.is_relative_to(ROOT) else path.name


def manifest(output: Path, formation: str, stage: str, prices: Path | None) -> None:
    """Record input, design and code hashes, parameters, versions and output hashes."""
    inputs = [HISTORIES, PARTITIONS, *DESIGN_FILES, Path(__file__), Path(peer.__file__)]
    if formation == '2025-12-31':
        inputs.append(COHORTS)
    if prices:
        inputs.append(prices)
    record = dict(
        stage=stage, formation=formation, window=FORMATIONS[formation], created=str(date.today()),
        inputs={_display(p): sha256(p) for p in inputs},
        parameters=dict(capital=CAPITAL, offset=OFFSET, move_limit=MOVE_LIMIT,
                        permutations=PERMUTATIONS, dirichlet_draws=DIRICHLET_DRAWS,
                        dirichlet_units=DIRICHLET_UNITS, bootstrap_draws=BOOTSTRAP_DRAWS,
                        block=BLOCK, costs=COSTS, seeds=SEEDS),
        versions=dict(python=platform.python_version(), numpy=np.__version__,
                      pandas=pd.__version__),
        outputs={p.name: sha256(p) for p in sorted(output.glob('*.csv'))})
    (output / 'manifest.json').write_text(json.dumps(record, indent=2, default=str),
                                          encoding='utf-8')


def run_stage(stage: str, formation: str, output: Path, prices_path: Path) -> None:
    """Run one stage. Scores are always written before any price is read."""
    if stage != 'scores':
        guard(formation)
    if prices_path == FROZEN_PRICES and stage != 'scores':
        verify(FROZEN_PRICES, SNAPSHOT_MANIFEST, 'snapshot_sha256', 'prices.csv')
    universe = build_universe(formation)
    output = new_directory(output)
    write_scores(universe, output)
    if stage == 'scores':
        manifest(output, formation, stage, None)
        return
    prices = load_prices(prices_path, list(universe.index), formation)
    checks = pd.concat([
        prices['moves'].assign(check='absolute daily move above 40%'),
        prices['adjustment_steps'].rename('value').rename_axis('ticker').reset_index()
        .assign(check='days the adjusted series changes relative to the close')])
    checks.to_csv(output / 'data_check.csv', index=False)
    if stage == 'run':
        # Protocol Section 4: a move above 40% must be resolved by hand first.
        if not prices['moves'].empty:
            raise SystemExit('Daily moves above 40% need review before the run; see data_check.csv')
        analyse(universe, prices, output)
    manifest(output, formation, stage, prices_path)


def main(argv: list[str] | None = None) -> None:
    """Command-line entry point."""
    parser = argparse.ArgumentParser(description=__doc__,
                                     formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument('--stage', choices=('scores', 'datacheck', 'run'), required=True)
    parser.add_argument('--formation', choices=sorted(FORMATIONS), required=True)
    parser.add_argument('--output', type=Path, required=True)
    parser.add_argument('--prices', type=Path, default=FROZEN_PRICES,
                        help='price panel; the June 2026 window needs a new snapshot')
    args = parser.parse_args(argv)
    run_stage(args.stage, args.formation, args.output, args.prices.resolve())


if __name__ == '__main__':
    main(sys.argv[1:])
