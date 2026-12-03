"""Does the share of missing rotation players explain TOTAL points beyond recent team totals? Diagnostic only; no model change, no release."""
import datetime as dt
import json
from collections import defaultdict
from pathlib import Path

import personnel_backtest as pb

REPORT = Path('reports/personnel_backtest_total.json')
TRAIN_SHARE = 0.6
MEASURES = ('minutes', 'points')
RULE = ('Fixed before first run. Target: total points of the game. Baseline: mean of the last 10 game totals of both teams. Extension: sum of the '
        'missing rotation shares of both teams (regular players of the last 10 games who did not play, weighted by recent minutes or recent points). '
        'Primary decision: chronological split inside 2026 (first 60 percent of games train, last 40 percent test). Effect counts as supported only if '
        '(1) the train coefficient interval lies below zero, (2) the interval of the coefficient fitted on the held-out part lies below zero, '
        '(3) held-out RMSE improves, and (4) the 2027 holdout coefficient is negative. Expected sign negative: more missing scorers, fewer points. '
        'No tuning of window or thresholds afterwards.')


def build_games(team_rows):
    by = defaultdict(list)
    for r in team_rows:
        by[r['game_id']].append(r)
    games, skipped = [], 0
    for gid, rows in by.items():
        home = [r for r in rows if r.get('home') is True]
        away = [r for r in rows if r.get('home') is False]
        ok = (len(rows) == 2 and len(home) == 1 and len(away) == 1 and home[0].get('pts') is not None and away[0].get('pts') is not None
              and str(home[0]['team_id']) == str(away[0]['opp_team_id']) and str(away[0]['team_id']) == str(home[0]['opp_team_id']))
        if not ok:
            skipped += 1
            continue
        games.append({'game_id': gid, 'date': str(home[0]['game_date']), 'home': str(home[0]['team_id']), 'away': str(away[0]['team_id']),
                      'total': float(home[0]['pts']) + float(away[0]['pts'])})
    games.sort(key=lambda g: (g['date'], g['game_id']))
    return games, skipped


def build_appearances(player_rows):
    app = defaultdict(lambda: defaultdict(dict))
    for r in player_rows:
        m = pb.minutes(r.get('min'))
        if m is None or m <= 0:
            continue
        app[r['game_id']][str(r['team_id'])][str(r['player_id'])] = (m, float(r.get('pts') or 0))
    return app


def feature_rows(games, app, measure):
    totals = defaultdict(list)
    hist = defaultdict(lambda: defaultdict(list))
    last_team, rows = {}, []
    for g in games:
        present = {s: app.get(g['game_id'], {}).get(g[s], {}) for s in ('home', 'away')}
        counts = {s: len(totals[g[s]]) for s in ('home', 'away')}
        if present['home'] and present['away'] and min(counts.values()) >= pb.MIN_PRIOR:
            f = {s: pb.team_features(g[s], counts[s], hist, last_team, present[s], totals) for s in ('home', 'away')}
            rows.append({'game_id': g['game_id'], 'date': g['date'], 'margin': g['total'],
                         'dS': (f['home'][0] + f['away'][0]) / 2, 'dA': f['home'][1] + f['away'][1]})
        for s in ('home', 'away'):
            t = g[s]
            for p, (m, pts) in present[s].items():
                hist[t][p].append((counts[s], m if measure == 'minutes' else pts))
                last_team[p] = t
            totals[t].append(g['total'])
    return rows


def decide(res):
    primary, holdout = res['primary_train60_test40_2026'], res['holdout_train_2026_test_2027']
    checks = {'train_ci_below_zero': primary['coefficient_train_ci95'][1] < 0,
              'heldout_ci_below_zero': primary['coefficient_test_alone_ci95'][1] < 0,
              'heldout_rmse_improves': primary['test_rmse_with_absence'] < primary['test_rmse_baseline'],
              'holdout_2027_coefficient_negative': holdout['coefficient_test_alone_points_per_unit_share'] < 0}
    return checks, all(checks.values())


def analyse(games26, app26, games27, app27):
    out = {}
    for measure in MEASURES:
        rows26, rows27 = feature_rows(games26, app26, measure), feature_rows(games27, app27, measure)
        cut = int(len(rows26) * TRAIN_SHARE)
        first, second = rows26[:cut], rows26[cut:]
        if len(first) < 200 or len(second) < 100 or len(rows27) < 30:
            out[measure] = {'status': 'too_few_games'}
            continue
        res = {'status': 'evaluated', 'primary_train60_test40_2026': pb.evaluate(first, second),
               'holdout_train_2026_test_2027': pb.evaluate(rows26, rows27)}
        res['primary_checks'], res['effect_supported'] = decide(res)
        out[measure] = res
    return out


def run(root=pb.ROOT):
    root = Path(root)
    report = {'schema': 'personnel-backtest-total-v1', 'generated_at_utc': dt.datetime.now(dt.timezone.utc).isoformat(), 'execution_ok': False,
              'diagnostic_only': True, 'betting_release': False, 'model_changed': False, 'preregistered_rule': RULE,
              'limitations': ['Absence is inferred from missing player log rows, not official reports; rest and coach decisions are not separated.',
                              'Baseline is a simple recent-total model, not the paper model.',
                              'Bookmaker totals already price known absences; this test shows information content against the baseline, not value against a line.',
                              'No historical lines stored, no profitability test.']}
    try:
        loaded = {}
        for season in (pb.TRAIN_SEASON, pb.TEST_SEASON):
            team, _ = pb.read_rows(root / 'team_game_logs' / ('season=' + str(season) + '.jsonl'))
            player, _ = pb.read_rows(root / 'player_game_logs' / ('season=' + str(season) + '.jsonl'))
            loaded[season] = (build_games(team)[0], build_appearances(player))
        report['results'] = analyse(loaded[pb.TRAIN_SEASON][0], loaded[pb.TRAIN_SEASON][1], loaded[pb.TEST_SEASON][0], loaded[pb.TEST_SEASON][1])
        report['execution_ok'] = True
    except Exception as exc:
        report['error'] = (type(exc).__name__ + ': ' + str(exc))[:800]
    REPORT.parent.mkdir(parents=True, exist_ok=True)
    REPORT.write_text(json.dumps(report, indent=2, allow_nan=False) + '\n')
    return report


if __name__ == '__main__':
    raise SystemExit(0 if run().get('execution_ok') else 1)
