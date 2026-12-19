"""Point-in-time and dividend audit of the December 2025 peer-stability study.

This script changes nothing in the frozen study. It reads the source workbook,
the reference tables and the frozen price snapshot, and writes four tables and
a manifest to a new folder:

- ``point_in_time.csv``: every December 2025 input of every security, classed
  as verified, unavailable at the formation date, or unverifiable, with the
  model features and study uses that depend on it.
- ``point_in_time_summary.csv``: the same classes counted by input.
- ``investec_split.csv``: the size of the one input known to use information
  published after 31 December 2025 (the Investec line split).
- ``dividend_check.csv``: for every security, the days on which Yahoo's
  adjusted close steps relative to the close (its recorded dividend ex-dates),
  and for the audited securities, the announced ex-dates from
  ``audit_dec2025/dividend_sources.csv``, with a consistency verdict.

Usage::

    python research/peer_stability/audit.py --output research/peer_stability/audit_dec2025/output

The output folder must not exist yet. Nothing here reads July to December 2026
returns: the price snapshot ends on 30 June 2026.
"""

from __future__ import annotations

import argparse
import json
import math
import re
import sys
from datetime import date, timedelta
from pathlib import Path

import pandas as pd

if __package__ in (None, ''):
    sys.path.insert(0, str(Path(__file__).resolve().parents[2]))

from research.peer_stability import portfolio as pf  # noqa: E402
from top40 import DUAL_LISTED_SHARES, WORKBOOK  # noqa: E402
from top40.data import load_inputs, read_workbook  # noqa: E402
from top40.features import add_derived_columns, dual_listed_shares  # noqa: E402

FORMATION = date(2025, 12, 31)
FIT_DATE = '2025-06-30'
EXCEL_EPOCH = date(1899, 12, 30)
WINDOW = ('2026-01-02', '2026-06-30')   # entry close and exit close of the study
SOURCES = pf.ROOT / 'research' / 'peer_stability' / 'audit_dec2025' / 'dividend_sources.csv'

# Which of the eight model features (invariant8) and which study steps use each
# workbook input. P/E is reconstructed in the workbook but the model uses
# earnings yield instead; sector is never a clustering input.
USES = {
    '1Y Return': ('return_1y', 'clustering'),
    'Avg Volume': ('log_turnover', 'clustering'),
    'Beta': ('beta_1y', 'clustering'),
    'Dividend Yield': ('dividend_yield', 'clustering'),
    'EPS': ('earnings_yield', 'clustering'),
    'Price': ('earnings_yield; dividend_yield; log_market_cap; log_sales_to_cap', 'clustering'),
    'Revenue': ('log_sales_to_cap', 'clustering'),
    'Shares': ('log_market_cap; log_sales_to_cap; log_turnover', 'clustering'),
    'Market Cap': ('log_market_cap; log_sales_to_cap', 'clustering'),
    'Volatility': ('annualised_volatility_1y', 'clustering'),
    'Sector': ('none', 'portfolio sector-balanced check and attribution only'),
    'Membership': ('universe', 'clustering and portfolio universe'),
    'P/E': ('none', 'not used (earnings yield replaces it)'),
}


def excel_date(serial: str) -> date | None:
    """Convert an Excel day number to a date; blank or zero means no date."""
    try:
        number = int(float(serial))
    except (TypeError, ValueError):
        return None
    return EXCEL_EPOCH + timedelta(days=number) if number > 0 else None


def sheet(name: str) -> pd.DataFrame:
    """One workbook sheet as a table, using its first row as column names."""
    rows = read_workbook()[name]
    column = lambda ref: re.sub(r'\d+', '', ref)  # noqa: E731
    header = {column(k): v for k, v in rows[0].items()}
    return pd.DataFrame([{header[column(k)]: v for k, v in row.items() if column(k) in header}
                         for row in rows[1:]])


def later_split(dual: pd.DataFrame) -> set[str]:
    """Dual-listed lines whose December 2025 split uses a disclosure dated after formation.

    A ``midpoint`` row averages the fractions disclosed at the other dates, so
    it depends on every disclosure in the table, including later ones.
    """
    later = set()
    for ticker, rows in dual.groupby('ticker'):
        midpoint = rows[(rows.decision_date == str(FORMATION)) & (rows.method == 'midpoint')]
        disclosed = pd.to_datetime(rows.loc[rows.method == 'disclosed', 'disclosure_date']).dt.date
        if len(midpoint) and (disclosed > FORMATION).any():
            later.add(ticker)
    return later


def classify(status: str, published: date | None, ticker: str, dependency: str,
             later: set[str]) -> tuple[str, str]:
    """Return (class, reason) for one workbook input.

    verified: the workbook's evidence gate passed and, where the input is a
    publication, it was published on or before 31 December 2025.
    unavailable at formation date: the value uses information published later.
    unverifiable: no archived as-of source confirms the value (reconstructed
    or unverified), although nothing shows it used later information.
    """
    if published and published > FORMATION:
        return 'unavailable at formation date', f'published {published}'
    if ticker in later and dependency in ('Shares', 'Market Cap'):
        return ('unavailable at formation date',
                'line split is the midpoint of the June 2025 and June 2026 disclosed fractions; '
                'the June 2026 notice is dated 2026-06-10')
    if status == 'VERIFIED':
        return 'verified', f'primary source, published {published}' if published else 'official review'
    if status == 'RECONSTRUCTED':
        return ('unverifiable', 'trailing window 2025-01-01 to 2025-12-31 uses no later price; '
                'vendor series retrieved later and not archive-certified')
    return 'unverifiable', 'workbook status UNVERIFIED'


def point_in_time() -> pd.DataFrame:
    """Classify every December 2025 input recorded in the workbook's PIT Evidence sheet."""
    evidence = sheet('PIT Evidence')
    rows = evidence[evidence.Snapshot.map(excel_date) == FORMATION]
    later = later_split(pd.read_csv(DUAL_LISTED_SHARES))
    records = []
    for row in rows.itertuples(index=False):
        status, dependency = row[evidence.columns.get_loc('Evidence status')], row.Dependency
        published = excel_date(row[evidence.columns.get_loc('Publication date')])
        kind, reason = classify(status, published, row.Ticker, dependency, later)
        features, use = USES[dependency]
        records.append(dict(ticker=row.Ticker, input=dependency, workbook_status=status,
                            period=excel_date(row[evidence.columns.get_loc('Period / date')]),
                            published=published, classification=kind, reason=reason,
                            model_features=features, study_use=use,
                            source=row.Source))
    table = pd.DataFrame(records).sort_values(['ticker', 'input'])
    if len(table) != 41 * len(USES) or table.duplicated(['ticker', 'input']).any():
        raise SystemExit('Expected one row per security and input for 41 securities')
    return table


def investec_split() -> pd.DataFrame:
    """Size of the later information in the Investec December 2025 split.

    Compares the midpoint fraction used by the model with the latest fraction
    disclosed by 31 December 2025 (June 2025), in log10 units and in units of
    the June 2025 range used for MinMax scaling.
    """
    dual = dual_listed_shares()
    features = add_derived_columns(load_inputs(), FIT_DATE)
    fit = features[features.decision_date == FIT_DATE]
    rows = []
    for ticker in ('INL', 'INP'):
        line = dual[dual.ticker == ticker].set_index('decision_date').fraction
        # log market cap rises with the line's fraction; log turnover falls with it.
        shift = math.log10(line[str(FORMATION)] / line[FIT_DATE])
        for feature, sign in (('log_market_cap', 1), ('log_turnover', -1)):
            span = fit[feature].max() - fit[feature].min()
            rows.append(dict(ticker=ticker, feature=feature,
                             fraction_june_2025=line[FIT_DATE], fraction_used=line[str(FORMATION)],
                             fraction_june_2026=line['2026-06-30'], log10_shift=sign * shift,
                             scaled_shift=sign * shift / span))
    return pd.DataFrame(rows)


def dividend_check(prices_path: Path = pf.FROZEN_PRICES) -> pd.DataFrame:
    """Compare Yahoo's dividend adjustment days with announced JSE ex-dates.

    A step in adjusted close / close marks a day on which Yahoo applied a
    dividend adjustment, which is its recorded ex-date. Only steps inside the
    holding window change the study's returns.
    """
    prices = pd.read_csv(prices_path, dtype={'symbol': str, 'date': str})
    sources = pd.read_csv(SOURCES, dtype=str)
    records = []
    for symbol, rows in prices.groupby('symbol'):
        ticker = symbol.removesuffix('.JO')
        rows = rows.sort_values('date').set_index('date')
        ratio = rows.adjusted_close / rows.close
        steps = ratio.index[1:][(ratio.pct_change().abs() > 1e-6).iloc[1:]].tolist()
        inside = [d for d in steps if WINDOW[0] < d <= WINDOW[1]]
        announced = sources[sources.ticker == ticker]
        announced_inside = [d for d in announced.ex_date.dropna()
                            if WINDOW[0] < d <= WINDOW[1]]
        audited = not announced.empty
        verdict = ('not audited' if not audited else
                   'consistent' if sorted(inside) == sorted(announced_inside) else 'DISCREPANCY')
        records.append(dict(ticker=ticker, yahoo_steps=';'.join(steps),
                            yahoo_steps_in_window=';'.join(inside),
                            announced_ex_dates=';'.join(announced.ex_date.dropna()),
                            announced_ex_dates_in_window=';'.join(announced_inside),
                            verdict=verdict))
    return pd.DataFrame(records).sort_values('ticker')


def main(argv: list[str] | None = None) -> None:
    """Write the audit tables and a manifest of every input and output hash."""
    parser = argparse.ArgumentParser(description=__doc__.split('\n')[0])
    parser.add_argument('--output', type=Path, required=True)
    args = parser.parse_args(argv)
    output = pf.new_directory(args.output)

    pit = point_in_time()
    tables = dict(
        point_in_time=pit,
        point_in_time_summary=pit.pivot_table(index='input', columns='classification',
                                              values='ticker', aggfunc='count', fill_value=0),
        investec_split=investec_split(),
        dividend_check=dividend_check())
    for name, table in tables.items():
        table.to_csv(output / f'{name}.csv', index=name == 'point_in_time_summary')

    inputs = [WORKBOOK, DUAL_LISTED_SHARES, pf.FROZEN_PRICES, SOURCES, Path(__file__)]
    record = dict(
        purpose='Point-in-time and dividend audit of the December 2025 peer-stability study',
        formation=str(FORMATION), holding_window=list(WINDOW), created=str(date.today()),
        inputs={pf._display(p): pf.sha256(p) for p in inputs},
        outputs={p.name: pf.sha256(p) for p in sorted(output.glob('*.csv'))},
        versions=dict(python=sys.version.split()[0], pandas=pd.__version__))
    (output / 'manifest.json').write_text(json.dumps(record, indent=2) + '\n', encoding='utf-8')
    print(f'Wrote {len(tables)} tables and manifest.json to {pf._display(output)}')


if __name__ == '__main__':
    main()
