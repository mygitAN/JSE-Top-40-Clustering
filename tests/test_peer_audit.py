"""Check the point-in-time classification rules of the December 2025 audit.

Every input below is invented, so each expected class can be read straight
from the rule. The tests use no prices and no network.
"""

import unittest
from datetime import date

import pandas as pd

from research.peer_stability import audit


class ClassifyTests(unittest.TestCase):
    """One test per rule in ``audit.classify``."""

    def test_verified_publication_before_formation(self):
        kind, _ = audit.classify('VERIFIED', date(2025, 9, 11), 'ABC', 'Revenue', set())
        self.assertEqual(kind, 'verified')

    def test_publication_after_formation_is_unavailable(self):
        # A later publication overrides even a VERIFIED status.
        kind, reason = audit.classify('VERIFIED', date(2026, 2, 1), 'ABC', 'EPS', set())
        self.assertEqual(kind, 'unavailable at formation date')
        self.assertIn('2026-02-01', reason)

    def test_later_line_split_marks_shares_and_cap_only(self):
        later = {'INL'}
        self.assertEqual(audit.classify('UNVERIFIED', None, 'INL', 'Shares', later)[0],
                         'unavailable at formation date')
        self.assertEqual(audit.classify('UNVERIFIED', None, 'INL', 'Market Cap', later)[0],
                         'unavailable at formation date')
        self.assertEqual(audit.classify('VERIFIED', date(2025, 5, 20), 'INL', 'Revenue', later)[0],
                         'verified')

    def test_reconstructed_and_unverified_are_unverifiable(self):
        self.assertEqual(audit.classify('RECONSTRUCTED', None, 'ABC', 'Beta', set())[0],
                         'unverifiable')
        self.assertEqual(audit.classify('UNVERIFIED', None, 'ABC', 'Sector', set())[0],
                         'unverifiable')


class LaterSplitTests(unittest.TestCase):
    """A midpoint split is flagged only when one of its disclosures is later."""

    def table(self, later_disclosure: str) -> pd.DataFrame:
        return pd.DataFrame([
            dict(decision_date='2025-06-30', ticker='X', method='disclosed', disclosure_date='2025-05-01'),
            dict(decision_date='2025-12-31', ticker='X', method='midpoint', disclosure_date=None),
            dict(decision_date='2026-06-30', ticker='X', method='disclosed',
                 disclosure_date=later_disclosure)])

    def test_flags_midpoint_using_a_later_notice(self):
        self.assertEqual(audit.later_split(self.table('2026-06-10')), {'X'})

    def test_ignores_midpoint_when_all_notices_are_earlier(self):
        self.assertEqual(audit.later_split(self.table('2025-11-01')), set())


class ExcelDateTests(unittest.TestCase):
    """Excel day numbers convert to dates; blanks and zeros mean no date."""

    def test_conversion(self):
        self.assertEqual(audit.excel_date('46022'), date(2025, 12, 31))
        self.assertIsNone(audit.excel_date(''))
        self.assertIsNone(audit.excel_date('0'))


if __name__ == '__main__':
    unittest.main()
