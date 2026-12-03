"""Diagnostic: is the model more overconfident early in the season? No model change, no release."""
import datetime as dt
import json
import runpy
import traceback
from pathlib import Path

import numpy as np
import pandas as pd

REPORT = Path('reports/early_season_audit.json')
SEED, BOOTSTRAP, MIN_FAV = 20261203, 4000, 0.65
RULE = ('Fixed before first run. Favorite events with model probability >= 0.65 only. Early = Oct-Dec games, late = Jan-Apr games. '
        'Gap = mean model probability minus observed win rate. Historical pooled seasons exclude the current season. '
        'Early-season overconfidence is supported only if the pooled early gap exceeds the pooled late gap with a bootstrap 95 percent '
        'interval above zero AND the early gap is larger than the late gap in at least 2/3 of the historical seasons. '
        'No threshold or window tuning afterwards.')


def prepare(z):
    z = z.dropna(subset=['p_home']).copy()
    z['date'] = pd.to_datetime(z['date'])
    fav_home = z.p_home >= 0.5
    z['p_fav'] = np.where(fav_home, z.p_home, 1 - z.p_home)
    z['fav_won'] = np.where(fav_home, z.won, 1 - z.won).astype(float)
    z['early'] = z.date.dt.month.isin([10, 11, 12])
    z['min_prior'] = np.minimum(z.prior_n_h, z.prior_n_a)
    return z[z.p_fav >= MIN_FAV]


def stats(g):
    n = len(g)
    if n == 0:
        return {'n': 0}
    return {'n': n, 'mean_probability': float(g.p_fav.mean()), 'observed_win_rate': float(g.fav_won.mean()),
            'gap': float(g.p_fav.mean() - g.fav_won.mean())}


def gap_difference(early, late, rng):
    if len(early) < 30 or len(late) < 30:
        return None
    e, l = early[['p_fav', 'fav_won']].to_numpy(), late[['p_fav', 'fav_won']].to_numpy()
    point = (e[:, 0].mean() - e[:, 1].mean()) - (l[:, 0].mean() - l[:, 1].mean())
    boots = []
    for _ in range(BOOTSTRAP):
        be, bl = e[rng.integers(0, len(e), len(e))], l[rng.integers(0, len(l), len(l))]
        boots.append((be[:, 0].mean() - be[:, 1].mean()) - (bl[:, 0].mean() - bl[:, 1].mean()))
    return {'early_minus_late_gap': float(point), 'ci95': [float(np.percentile(boots, 2.5)), float(np.percentile(boots, 97.5))]}


def analyse(z, current_season):
    rng = np.random.default_rng(SEED)
    f = prepare(z)
    hist = f[f.season != current_season]
    cur = f[f.season == current_season]
    by_season = {}
    for season, g in hist.groupby('season'):
        by_season[str(int(season))] = {'early': stats(g[g.early]), 'late': stats(g[~g.early])}
    pooled = gap_difference(hist[hist.early], hist[~hist.early], rng)
    seasons_with_larger_early = sum(1 for v in by_season.values() if v['early']['n'] >= 10 and v['late']['n'] >= 10 and v['early']['gap'] > v['late']['gap'])
    seasons_compared = sum(1 for v in by_season.values() if v['early']['n'] >= 10 and v['late']['n'] >= 10)
    bins = []
    for lo, hi in [(0, 10), (10, 20), (20, 30), (30, 200)]:
        g = hist[(hist.min_prior >= lo) & (hist.min_prior < hi)]
        row = stats(g)
        row.update(min_prior_games_from=lo, min_prior_games_to=hi)
        bins.append(row)
    supported = bool(pooled is not None and pooled['ci95'][0] > 0 and seasons_compared > 0
                     and seasons_with_larger_early / seasons_compared >= 2 / 3)
    return {'historical_pooled': {'early': stats(hist[hist.early]), 'late': stats(hist[~hist.early]), 'difference': pooled},
            'historical_by_season': by_season, 'seasons_early_gap_larger': seasons_with_larger_early,
            'seasons_compared': seasons_compared, 'historical_by_min_prior_games': bins,
            'current_season': {'season': int(current_season), 'early': stats(cur[cur.early]), 'late': stats(cur[~cur.early])},
            'early_season_overconfidence_supported': supported}


def main():
    now = dt.datetime.now(dt.timezone.utc)
    report = {'created_at_utc': now.isoformat(), 'execution_ok': False, 'diagnostic_only': True, 'betting_release': False,
              'production_model_changed': False, 'rule': RULE,
              'limitations': ['Forward probabilities come from the frozen model reproduction in scripts/test_model.py.',
                              'Gaps include no model uncertainty; seasons are not independent of model design.',
                              'Even a supported result would only justify a separate, pre-declared test of an early-season shrinkage; it would not change the model or release anything.']}
    try:
        env = runpy.run_path('scripts/test_model.py')
        if not env['report']['execution_ok']:
            raise RuntimeError('Base model reproduction failed: ' + str(env['report'].get('error')))
        z = env['oos'].copy().reset_index(drop=True)
        games = env['games'].copy()
        aligned = games[games.game_date >= pd.Timestamp(z.date.min())].reset_index(drop=True)
        if len(aligned) != len(z) or not np.allclose(aligned.margin, z.actual_margin):
            raise ValueError('Cannot align forward predictions with games; no guessed row attribution')
        z['prior_n_h'], z['prior_n_a'] = aligned['prior_n_h'].to_numpy(), aligned['prior_n_a'].to_numpy()
        z['won'] = (z.actual_margin > 0).astype(int)
        current = now.year + int(now.month >= 10)
        report.update(analyse(z, current))
        report['execution_ok'] = True
    except Exception as exc:
        report.update(error_type=type(exc).__name__, error=str(exc)[:4000], traceback=traceback.format_exc()[-6000:])
    Path('reports').mkdir(exist_ok=True)
    REPORT.write_text(json.dumps(report, indent=2, allow_nan=False) + '\n')
    return report


if __name__ == '__main__':
    raise SystemExit(0 if main()['execution_ok'] else 1)
