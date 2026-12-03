"""Diagnostic: are the model's margin and total distributions calibrated (basis for handicap and over/under probabilities)? No model change, no release."""
import datetime as dt
import json
import runpy
import traceback
from pathlib import Path

import numpy as np
import pandas as pd

REPORT = Path('reports/total_handicap_audit.json')
LEVELS = [0.10, 0.25, 0.50, 0.75, 0.90]
TOLERANCE, MIN_RESIDUALS = 0.03, 200
RULE = ('Fixed before first run. For every forward prediction the probability integral transform (PIT) is the share of the preceding 365 days of '
        'forward errors (at least 200) that lie at or below the realised error. If the model distribution behind handicap and over/under '
        'probabilities is calibrated, P(PIT <= level) equals the level. Calibrated means: for the pooled seasons 2024-2026 and for BOTH targets '
        '(margin, total) every level in 10, 25, 50, 75, 90 percent deviates by at most 3 percentage points. Otherwise the deviation and its sign are reported. '
        'The current season is shown separately with the same tolerance (small samples are noisy). No tolerance or level tuning afterwards.')


def pit_frame(oos):
    z = oos.copy()
    z['date'] = pd.to_datetime(z['date'])
    z = z.sort_values('date').reset_index(drop=True)
    for target in ('margin', 'total'):
        z['err_' + target] = z['actual_' + target] - z['pred_' + target]
        z['pit_' + target] = np.nan
    for period in sorted(z.date.dt.to_period('M').unique()):
        start = period.start_time
        idx = np.flatnonzero((z.date.dt.to_period('M') == period).to_numpy())
        old = z[(z.date < start) & (z.date >= start - pd.Timedelta(days=365))]
        if len(old) < MIN_RESIDUALS:
            continue
        for target in ('margin', 'total'):
            errors = np.sort(old['err_' + target].to_numpy())
            actual = z.loc[idx, 'err_' + target].to_numpy()
            z.loc[idx, 'pit_' + target] = np.searchsorted(errors, actual, side='right') / len(errors)
    return z.dropna(subset=['pit_margin', 'pit_total'])


def wilson(k, n, zz=1.959963984540054):
    if n == 0:
        return None
    p = k / n
    den = 1 + zz * zz / n
    c = (p + zz * zz / (2 * n)) / den
    h = zz * np.sqrt(p * (1 - p) / n + zz * zz / (4 * n * n)) / den
    return [float(c - h), float(c + h)]


def level_table(z, target):
    rows = []
    for level in LEVELS:
        k = int((z['pit_' + target] <= level).sum())
        n = len(z)
        rows.append({'level': level, 'n': n, 'observed': k / n if n else None, 'deviation': k / n - level if n else None, 'wilson95': wilson(k, n)})
    return rows


def summary(z):
    out = {'n': len(z)}
    for target in ('margin', 'total'):
        out[target] = {'levels': level_table(z, target), 'mean_error': float(z['err_' + target].mean()) if len(z) else None,
                       'mae': float(z['err_' + target].abs().mean()) if len(z) else None}
    return out


def is_calibrated(s):
    return bool(s['n'] > 0 and all(abs(r['deviation']) <= TOLERANCE for t in ('margin', 'total') for r in s[t]['levels']))


def analyse(oos, current_season):
    z = pit_frame(oos)
    pooled = z[(z.season >= 2024) & (z.season <= current_season - 1)]
    cur = z[z.season == current_season]
    z = z.copy()
    z['early'] = z.date.dt.month.isin([10, 11, 12])
    z['total_band'] = pd.qcut(z.pred_total, 3, labels=['low_predicted_total', 'mid_predicted_total', 'high_predicted_total'])
    z['margin_band'] = pd.cut(z.pred_margin.abs(), [-1, 3, 7, 100], labels=['close_game_abs_margin_below_3', 'abs_margin_3_to_7', 'big_favorite_abs_margin_above_7'])
    hist = z[z.season < current_season]
    result = {'pooled_2024_to_previous_season': summary(pooled), 'current_season': {'season': int(current_season), **summary(cur)},
              'by_season': {str(int(s)): summary(g) for s, g in z.groupby('season') if s >= 2022},
              'early_vs_late_history': {'early_oct_dec': summary(hist[hist.early]), 'late_jan_apr': summary(hist[~hist.early])},
              'by_predicted_total_band_history': {str(k): summary(g) for k, g in hist.groupby('total_band', observed=True)},
              'by_predicted_margin_band_history': {str(k): summary(g) for k, g in hist.groupby('margin_band', observed=True)}}
    result['distribution_calibrated_by_rule'] = is_calibrated(result['pooled_2024_to_previous_season'])
    result['current_season_within_tolerance'] = is_calibrated(result['current_season'])
    return result


def main():
    now = dt.datetime.now(dt.timezone.utc)
    report = {'created_at_utc': now.isoformat(), 'execution_ok': False, 'diagnostic_only': True, 'betting_release': False,
              'production_model_changed': False, 'rule': RULE,
              'limitations': ['Tests the model error distribution, not historical bookmaker lines (none stored); calibration here is necessary, not sufficient for value.',
                              'Residual windows of the model are reproduced from scripts/test_model.py forward predictions.',
                              'No profitability or price validation; no injury adjustment.']}
    try:
        env = runpy.run_path('scripts/test_model.py')
        if not env['report']['execution_ok']:
            raise RuntimeError('Base model reproduction failed: ' + str(env['report'].get('error')))
        oos = env['oos'].copy()
        current = now.year + int(now.month >= 10)
        report.update(analyse(oos, current))
        report['execution_ok'] = True
    except Exception as exc:
        report.update(error_type=type(exc).__name__, error=str(exc)[:4000], traceback=traceback.format_exc()[-6000:])
    Path('reports').mkdir(exist_ok=True)
    REPORT.write_text(json.dumps(report, indent=2, allow_nan=False, default=str) + '\n')
    return report


if __name__ == '__main__':
    raise SystemExit(0 if main()['execution_ok'] else 1)
