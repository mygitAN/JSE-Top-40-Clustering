"""Peer-set stability scores between two formation dates. No returns or fitting.

The only membership inputs are the two dated columns in the history CSV. The
defaults are the December 2025 formation (June and December 2025); the June
2026 addendum passes December 2025 and June 2026 instead.
Scores describe peer composition. They do not measure investment risk.
"""

import argparse
import csv
import re
from pathlib import Path
from typing import TextIO


EARLIER = '2025-06-30'
LATER = '2025-12-31'
INVESTEC = {'INL', 'INP'}


def _label(value: str, line: int) -> int | None:
    """Accept integer IDs and the study's CSV form 1.0, with blanks for absence."""
    value = value.strip()
    if not value:
        return None
    if not re.fullmatch(r'[0-9]+(?:\.0+)?', value):
        raise ValueError(f'Invalid cluster identifier on line {line}')
    return int(value.split('.')[0])


def _continuing(history: TextIO, earlier: str = EARLIER,
                later: str = LATER) -> dict[str, tuple[int, int]]:
    """Restrict both peer sets to the same tickers before comparing them."""
    reader = csv.reader(history)
    header = next(reader, [])
    fields = ('ticker', earlier, later)
    if any(header.count(field) != 1 for field in fields):
        raise ValueError('Expected one ticker column and one column for each formation date')
    ticker_col, old_col, new_col = (header.index(field) for field in fields)

    seen = set()
    common = {}
    for row in reader:
        if not row:
            continue
        if len(row) <= max(ticker_col, old_col, new_col):
            raise ValueError(f'Missing formation field on line {reader.line_num}')
        ticker = row[ticker_col].strip().upper()
        # Duplicates must fail even if one of the records would be filtered out.
        if not ticker or ticker in seen:
            raise ValueError(f'Empty or repeated ticker on line {reader.line_num}')
        seen.add(ticker)
        old = _label(row[old_col], reader.line_num)
        new = _label(row[new_col], reader.line_num)
        if old is not None and new is not None:
            common[ticker] = old, new
    if not common:
        raise ValueError('No continuing instruments at the two formation dates')
    return common


def stability_scores(history: TextIO, *, earlier: str = EARLIER, later: str = LATER,
                     exclude_investec_pair: bool = False) -> list[dict]:
    """Return full-precision scores for all continuing lines, including non-movers."""
    return peer_scores(_continuing(history, earlier, later),
                       exclude_investec_pair=exclude_investec_pair)


def peer_scores(common: dict, *, exclude_investec_pair: bool = False) -> list[dict]:
    """Score memberships already restricted to continuing tickers.

    ``common`` maps each continuing ticker to its (earlier, later) group label.
    Labels are only compared within one date, so raw and aligned labels give
    identical scores. The seed sensitivity calls this directly.
    """
    records = []
    for ticker, (old, new) in sorted(common.items()):
        # The two listings can make one company's neighbourhood look persistent.
        # The sensitivity removes only their mutual relationship.
        excluded = INVESTEC if exclude_investec_pair and ticker in INVESTEC else {ticker}
        previous = {t for t, (a, _) in common.items() if a == old} - excluded
        current = {t for t, (_, b) in common.items() if b == new} - excluded
        shared = len(previous & current)
        union = len(previous | current)
        records.append({
            'ticker': ticker,
            'previous_matched_group': old,
            'current_matched_group': new,
            'same_group_label': old == new,
            'previous_peer_ids': ', '.join(sorted(previous)),
            'current_peer_ids': ', '.join(sorted(current)),
            'previous_peers': len(previous),
            'current_peers': len(current),
            'shared_peers': shared,
            'union_peers': union,
            # Missing denominators are uninformative, even for an unchanged label.
            'peer_stability_score': shared / union if union else None,
            'peer_retention': shared / len(previous) if previous else None,
        })
    return records


def main() -> None:
    """Export one new score table, leaving all existing evidence untouched."""
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--input', type=Path, required=True)
    parser.add_argument('--output', type=Path, required=True)
    parser.add_argument('--exclude-investec-pair', action='store_true')
    args = parser.parse_args()
    with args.input.open(encoding='utf-8-sig', newline='') as history:
        records = stability_scores(history, exclude_investec_pair=args.exclude_investec_pair)
    args.output.parent.mkdir(parents=True, exist_ok=True)
    with args.output.open('x', encoding='utf-8', newline='') as destination:
        writer = csv.DictWriter(destination, fieldnames=records[0].keys())
        writer.writeheader()
        writer.writerows(records)


if __name__ == '__main__':
    main()
