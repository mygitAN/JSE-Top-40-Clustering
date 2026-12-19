"""Check the December score definitions on invented memberships only."""

import unittest
from io import StringIO

from research.peer_stability.scores import stability_scores


def scores(rows, **kwargs):
    """Make an in-memory history with a deliberately irrelevant later column."""
    history = StringIO('ticker,2025-06-30,2025-12-31,2026-06-30\n' + rows)
    return {record['ticker']: record for record in stability_scores(history, **kwargs)}


class PeerStabilityTests(unittest.TestCase):
    """Exercise cases where matched labels can obscure a change of peers."""

    def test_expansion_and_relabelling(self):
        """Retaining all peers need not imply an unchanged neighbourhood."""
        first = scores('A,1,1,x\nB,1,1,x\nC,2,1,x\nD,2,1,x\n')
        second = scores('A,1,8,\nB,1,8,\nC,2,8,\nD,2,8,\n')
        self.assertTrue(first['A']['same_group_label'])
        self.assertFalse(second['A']['same_group_label'])
        for sample in (first, second):
            self.assertEqual(sample['A']['peer_retention'], 1.0)
            self.assertEqual(sample['A']['peer_stability_score'], 1 / 3)

    def test_index_changes_and_future_status(self):
        """Entries, exits and a later disappearance cannot affect the score."""
        basic = scores('A,0,3,4\nB,0.0,3.0,4\n')
        changed = scores('A,0,3,\nB,0,3,8\nEXIT,0,,\nENTRY,,3,8\nLATER,,,4\n')
        self.assertEqual(basic, changed)
        self.assertEqual(set(basic), {'A', 'B'})
        self.assertEqual(basic['A']['shared_peers'], 1)
        self.assertEqual(basic['A']['peer_stability_score'], 1.0)

    def test_loss_of_peers_and_singletons(self):
        """A lone security's self-membership must never count as a peer."""
        records = scores('A,1,1,\nB,1,2,\nC,3,2,\nD,4,4,\n')
        self.assertTrue(records['A']['same_group_label'])
        self.assertEqual(records['A']['peer_stability_score'], 0.0)
        self.assertEqual(records['A']['peer_retention'], 0.0)
        self.assertEqual(records['B']['union_peers'], 2)
        self.assertEqual(records['C']['peer_stability_score'], 0.0)
        self.assertIsNone(records['C']['peer_retention'])
        self.assertIsNone(records['D']['peer_stability_score'])
        self.assertIsNone(records['D']['peer_retention'])

    def test_dual_listing_sensitivity(self):
        """Exclude the mutual pair only, keeping both lines for other peers."""
        fixture = 'INL,1,1,\nINP,1,1,\nA,1,2,\n'
        base = scores(fixture)
        check = scores(fixture, exclude_investec_pair=True)
        self.assertEqual(base['INL']['peer_stability_score'], 0.5)
        self.assertEqual(check['INL']['peer_stability_score'], 0.0)
        self.assertEqual(check['INP']['peer_stability_score'], 0.0)
        self.assertEqual(check['A'], base['A'])

    def test_invalid_histories(self):
        """Reject ambiguous assignments, including duplicates outside the overlap."""
        for rows in ('', 'A,1,,\nB,,3,\n', 'A,1,2,\na,1,,\n', ',1,2,\n',
                     'A,1.2,2,\n', 'A,1,NA,\n', 'A,1,-1,\n', 'A,1\n'):
            with self.subTest(rows=rows), self.assertRaises(ValueError):
                scores(rows)
        for header in ('ticker,2025-06-30', 'ticker,2025-06-30,2025-12-31,2025-12-31'):
            with self.subTest(header=header), self.assertRaises(ValueError):
                stability_scores(StringIO(header + '\nA,1,2,3\n'))
