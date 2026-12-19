"""Check the peer-stability portfolio accounting on invented data only.

No test reads the study's price panel or memberships. Every company, score
and price path below is made up so that the expected answer can be worked
out by hand. The one exception, RecordTests, reads no prices either: it only
checks that the committed December 2025 outputs still match their manifest.
"""

import itertools
import json
import tempfile
import unittest
from datetime import date
from pathlib import Path
from unittest import mock

import numpy as np
import pandas as pd

from research.peer_stability import portfolio as pf


def universe() -> pd.DataFrame:
    """Seven invented securities: one dual listing, two sectors and one entrant."""
    rows = [
        # ticker, company, sector, continuing, score
        ('A', 'A', 'X', True, 0.0),
        ('B', 'B', 'X', True, 0.5),
        ('C', 'C', 'X', True, 1.0),
        ('INL', 'INVESTEC', 'Financials', True, 0.4),
        ('INP', 'INVESTEC', 'Financials', True, 0.6),
        ('D', 'D', 'Financials', True, 0.2),
        ('NEW', 'NEW', 'X', False, np.nan),
    ]
    frame = pd.DataFrame(rows, columns=['ticker', 'company', 'sector', 'continuing', 'score'])
    frame = frame.set_index('ticker')
    for column in ('retention', 'label_same', 'score_seed_mean', 'score_no_investec_pair'):
        frame[column] = frame.score
    return frame


def prices(days: int = 30, seed: int = 0) -> dict:
    """Invented positive price paths for every security, in the load_prices layout."""
    rng = np.random.default_rng(seed)
    dates = pd.bdate_range('2026-01-02', periods=days).strftime('%Y-%m-%d')
    steps = 1 + rng.normal(0.001, 0.02, size=(days, 7))
    steps[0] = 1
    adjusted = pd.DataFrame(100 * np.cumprod(steps, axis=0), index=dates, columns=universe().index)
    return dict(adjusted=adjusted, close=adjusted * 0.98, entry=dates[0], exit=dates[-1],
                moves=pd.DataFrame(columns=['series', 'ticker', 'date', 'move']),
                adjustment_steps=pd.Series(0, index=adjusted.columns))


class WeightTests(unittest.TestCase):
    """The three appetites, the Investec split and unscored companies."""

    def test_tilt_formula(self):
        """Scored companies share m/G in proportion to 0.1 + s or 1.1 - s."""
        scores = pd.Series({'a': 0.0, 'b': 0.5, 'c': 1.0, 'u': np.nan})
        averse = pf.tilt(scores, 'risk_averse')
        seeking = pf.tilt(scores, 'risk_seeking')
        expected = 0.75 * np.array([0.1, 0.6, 1.1]) / 1.8
        np.testing.assert_allclose(averse[['a', 'b', 'c']], expected)
        np.testing.assert_allclose(seeking[['a', 'b', 'c']], expected[::-1])
        for weights in (averse, seeking, pf.tilt(scores, 'neutral')):
            self.assertAlmostEqual(weights.sum(), 1.0)
            self.assertAlmostEqual(weights['u'], 0.25)
        self.assertAlmostEqual(averse['c'] / averse['a'], 11.0)

    def test_no_contrast_is_neutral(self):
        """Tied scores or a single scored company leave every appetite neutral."""
        for scores in (pd.Series({'a': 0.3, 'b': 0.3, 'u': np.nan}),
                       pd.Series({'a': 0.3, 'u': np.nan, 'v': np.nan})):
            for appetite in pf.APPETITES:
                np.testing.assert_allclose(pf.tilt(scores, appetite), 1 / 3)

    def test_investec_split_and_entrant(self):
        """Investec scores as the mean of its lines, splits its weight, and entrants stay neutral."""
        frame = universe()
        scores = pf.company_scores(frame, 'score')
        self.assertAlmostEqual(scores['INVESTEC'], 0.5)
        self.assertTrue(np.isnan(scores['NEW']))
        company = pf.tilt(scores, 'risk_averse')
        self.assertAlmostEqual(company['NEW'], 1 / 6)
        securities = pf.split_to_securities(company, frame)
        self.assertAlmostEqual(securities['INL'], company['INVESTEC'] / 2)
        self.assertAlmostEqual(securities['INP'], company['INVESTEC'] / 2)
        self.assertAlmostEqual(securities.sum(), 1.0)

    def test_one_missing_line_leaves_company_unscored(self):
        """A company with any unscored listing keeps its equal weight."""
        frame = universe()
        frame.loc['INP', 'score'] = np.nan
        self.assertTrue(np.isnan(pf.company_scores(frame, 'score')['INVESTEC']))

    def test_mirror_identity(self):
        """D minus equals minus (0.1 + mean) / (1.1 - mean) times D plus."""
        rng = np.random.default_rng(1)
        scores = pd.Series(rng.uniform(size=12), index=list('abcdefghijkl'))
        scores[['k', 'l']] = np.nan
        returns = pd.Series(rng.normal(size=12), index=scores.index)
        neutral = pf.tilt(scores, 'neutral')
        d_plus = (pf.tilt(scores, 'risk_averse') - neutral) @ returns
        d_minus = (pf.tilt(scores, 'risk_seeking') - neutral) @ returns
        mean = scores.dropna().mean()
        self.assertAlmostEqual(d_minus, -(0.1 + mean) / (1.1 - mean) * d_plus)


class SectorTests(unittest.TestCase):
    """The required sector-balanced check and its within-sector null."""

    def setUp(self):
        """Two sectors; Y has a single scored company and must stay neutral."""
        self.scores = pd.Series({'a': 0.0, 'b': 0.4, 'c': 0.9, 'd': 0.2, 'u': np.nan})
        self.sectors = pd.Series({'a': 'X', 'b': 'X', 'c': 'X', 'd': 'Y', 'u': 'Y'})

    def test_sector_budgets_are_neutral(self):
        """Each sector keeps n/G, and a sector without a contrast stays equal."""
        weights = pf.sector_balanced(self.scores, self.sectors, 'risk_averse')
        budgets = weights.groupby(self.sectors).sum()
        self.assertAlmostEqual(budgets['X'], 3 / 5)
        self.assertAlmostEqual(budgets['Y'], 2 / 5)
        self.assertAlmostEqual(weights['d'], 1 / 5)
        self.assertAlmostEqual(weights['u'], 1 / 5)

    def test_within_sector_shuffle_is_centred(self):
        """Averaged over every within-sector permutation, the weights are exactly neutral."""
        values = self.scores.copy()
        total = pd.Series(0.0, index=values.index)
        orders = list(itertools.permutations(self.scores[['a', 'b', 'c']]))
        for order in orders:
            values[['a', 'b', 'c']] = order
            total += pf.sector_balanced(values, self.sectors, 'risk_averse')
        np.testing.assert_allclose(total / len(orders), 1 / 5)

    def test_shuffle_never_crosses_sectors(self):
        """Within-sector shuffles keep each sector's set of scores unchanged."""
        seen = []

        def weigh(values):
            seen.append(values.copy())
            return pf.tilt(values, 'neutral')

        returns = pd.Series(0.0, index=self.scores.index)
        pf.shuffle_null(self.scores, returns, weigh, np.random.default_rng(0), 50, self.sectors)
        for values in seen:
            self.assertEqual(sorted(values[['a', 'b', 'c']]), sorted(self.scores[['a', 'b', 'c']]))
            self.assertEqual(values['d'], 0.2)

    def test_plus_one_p_value_counts_ties(self):
        """p = (1 + number at least as extreme) / (draws + 1), two-sided."""
        self.assertAlmostEqual(pf.permutation_p(1.0, np.array([-2.0, 0.5, 1.0, -1.0])), 0.8)


class MeasurementTests(unittest.TestCase):
    """Wealth, drawdown, volatility and the block bootstrap."""

    def test_wealth_reconciles_with_holdings(self):
        """Daily wealth is R100,000 times weighted relative prices, never rebalanced."""
        relative = pd.DataFrame({'a': [1.0, 1.1, 1.21], 'b': [1.0, 0.9, 1.0]})
        weights = pd.Series({'a': 0.25, 'b': 0.75})
        path = pf.wealth_path(relative, weights)
        np.testing.assert_allclose(path, [100_000, 95_000, 105_250])

    def test_drawdown_includes_entry(self):
        """The running peak starts at entry, and columns are handled separately."""
        self.assertAlmostEqual(float(pf.max_drawdown([100, 120, 90, 130, 117])), 0.25)
        self.assertAlmostEqual(float(pf.max_drawdown([100, 80, 90])), 0.2)
        both = np.array([[100, 100], [120, 80], [90, 90]])
        np.testing.assert_allclose(pf.max_drawdown(both), [0.25, 0.2])

    def test_constant_growth_has_no_volatility(self):
        """A path growing at one steady rate has zero volatility."""
        self.assertAlmostEqual(pf.annual_volatility(100 * 1.01 ** np.arange(10)), 0.0)

    def test_circular_blocks(self):
        """Blocks wrap at the end, are consecutive and are truncated to the length."""
        rng = np.random.Generator(np.random.PCG64(424))
        index = pf.block_indices(7, 3, rng)
        self.assertEqual(len(index), 7)
        self.assertTrue(((index >= 0) & (index < 7)).all())
        for start in (0, 3):
            self.assertEqual((index[start + 1] - index[start]) % 7, 1)

    def test_bootstrap_is_reproducible_and_exact_for_constant_returns(self):
        """Steady daily returns compound to the same answer in any order."""
        daily = np.full((20, 3), 0.01)
        weights = np.array([[0.2, 0.5], [0.3, 0.25], [0.5, 0.25]])
        result = pf.bootstrap_terminal(daily, weights, 25, 10, 424)
        np.testing.assert_allclose(result, 1.01 ** 20 - 1)
        noisy = np.random.default_rng(2).normal(0, 0.01, (20, 3))
        np.testing.assert_array_equal(pf.bootstrap_terminal(noisy, weights, 5, 10, 424),
                                      pf.bootstrap_terminal(noisy, weights, 5, 10, 424))

    def test_dirichlet_draws_centre_on_the_tilt(self):
        """Draws keep unscored companies fixed, sum to one and average to the target."""
        scores = pd.Series({'a': 0.0, 'b': 0.5, 'c': 1.0, 'u': np.nan})
        draws = pf.dirichlet_weights(scores, 'risk_averse', 421, 20_000)
        np.testing.assert_allclose(draws.sum(axis=1), 1.0)
        np.testing.assert_allclose(draws[:, 3], 0.25)
        np.testing.assert_allclose(draws.mean(axis=0), pf.tilt(scores, 'risk_averse'), atol=0.005)


class SafeguardTests(unittest.TestCase):
    """Held-out dates, overwrite protection and the order of reading inputs."""

    def test_held_out_window_is_guarded(self):
        """June 2026 cannot be evaluated before 5 January 2027."""
        with self.assertRaises(SystemExit):
            pf.guard('2026-06-30', date(2027, 1, 4))
        pf.guard('2026-06-30', date(2027, 1, 5))
        pf.guard('2025-12-31', date(2026, 12, 19))

    def test_refuses_to_overwrite(self):
        """An existing output directory is never reused."""
        with tempfile.TemporaryDirectory() as folder, self.assertRaises(SystemExit):
            pf.new_directory(Path(folder))

    def test_scores_are_saved_before_prices_are_read(self):
        """The runner writes scores and weights before it asks for any price."""

        class Stop(Exception):
            """Halts the run once the order has been checked."""

        def fake_prices(*_):
            self.assertTrue((output / 'scores.csv').exists())
            self.assertTrue((output / 'company_weights.csv').exists())
            raise Stop

        with tempfile.TemporaryDirectory() as folder:
            output = Path(folder) / 'run'
            with mock.patch.object(pf, 'build_universe', return_value=universe()), \
                    mock.patch.object(pf, 'load_prices', side_effect=fake_prices), \
                    self.assertRaises(Stop):
                pf.run_stage('datacheck', '2025-12-31', output, Path('invented.csv'))

    def test_load_prices_checks_and_lists_large_moves(self):
        """Entry follows formation, large moves are listed and gaps are refused."""
        rows = []
        for day, close in zip(['2025-12-31', '2026-01-02', '2026-01-05', '2026-06-30'],
                              [10.0, 10.0, 15.0, 15.0]):
            rows += [dict(date=day, symbol='A.JO', close=close, adjusted_close=close),
                     dict(date=day, symbol='B.JO', close=20.0, adjusted_close=19.0)]
        with tempfile.TemporaryDirectory() as folder:
            path = Path(folder) / 'prices.csv'
            pd.DataFrame(rows).to_csv(path, index=False)
            loaded = pf.load_prices(path, ['A', 'B'], '2025-12-31')
            self.assertEqual((loaded['entry'], loaded['exit']), ('2026-01-02', '2026-06-30'))
            self.assertEqual(set(loaded['moves'].ticker), {'A'})
            self.assertEqual(len(loaded['moves']), 2)
            pd.DataFrame(rows[:-1]).to_csv(path, index=False)
            with self.assertRaises(SystemExit):
                pf.load_prices(path, ['A', 'B'], '2025-12-31')


class EndToEndTests(unittest.TestCase):
    """The whole analysis on invented paths, with small draw counts for speed."""

    def test_analysis_writes_consistent_results(self):
        """Every file is written, weights sum to one and the mirror identity holds."""
        small = dict(PERMUTATIONS=99, DIRICHLET_DRAWS=200, BOOTSTRAP_DRAWS=50)
        with tempfile.TemporaryDirectory() as folder, mock.patch.multiple(pf, **small):
            output = Path(folder)
            pf.analyse(universe(), prices(), output)
            for name in ('weights', 'daily_returns', 'wealth', 'outcomes', 'contrasts',
                         'attribution', 'allocation_draws', 'allocation_summary', 'sensitivity'):
                self.assertTrue((output / f'{name}.csv').exists(), name)
            contrasts = pd.read_csv(output / 'contrasts.csv', index_col=0)
            self.assertAlmostEqual(contrasts.loc['mirror_identity_residual', 'value'], 0.0)
            self.assertTrue(0 < contrasts.loc['d_plus', 'p_value'] <= 1)
            weights = pd.read_csv(output / 'weights.csv', index_col=0)
            for column in pf.APPETITES:
                self.assertAlmostEqual(weights[column].sum(), 1.0)
            outcomes = pd.read_csv(output / 'outcomes.csv', index_col=0)
            wealth = pd.read_csv(output / 'wealth.csv', index_col=0)
            self.assertAlmostEqual(outcomes.loc['neutral', 'terminal_wealth'],
                                   wealth['neutral'].iloc[-1])


class RecordTests(unittest.TestCase):
    """The committed December 2025 run is a record: its files must not drift."""

    def test_december_run_matches_its_manifest(self):
        # The notebook's section 9 displays these files, so an edited or
        # regenerated output must fail here rather than change what is shown.
        run = pf.ROOT / 'research' / 'peer_stability' / 'run_dec2025'
        manifest = json.loads((run / 'manifest.json').read_text(encoding='utf-8'))
        self.assertTrue(manifest['outputs'])
        for name, recorded in manifest['outputs'].items():
            with self.subTest(file=name):
                self.assertEqual(pf.sha256(run / name), recorded)


if __name__ == '__main__':
    unittest.main()
