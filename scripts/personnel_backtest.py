"""Retrospective personnel backtest. Diagnostic only; no model change, no release."""
import datetime as dt
import hashlib
import json
import math
from collections import defaultdict
from pathlib import Path

import numpy as np

SCHEMA = 'personnel-backtest-v1'
ROOT = Path('data/nba')
REPORT = Path('reports/personnel_backtest.json')
TRAIN_SEASON, TEST_SEASON = 2026, 2027
WINDOW, MIN_PRIOR, MIN_APPS = 10, 10, 3
BOOTSTRAP, SEED = 2000, 12345
MEASURES = ('minutes', 'production')


def minutes(value):
    if isinstance(value, bool) or value is None:
        return None
    if isinstance(value, (int, float)):
        return float(value) if math.isfinite(value) and value >= 0 else None
    if isinstance(value, str):
        text = value.strip()
        try:
            if ':' in text:
                m, s = text.split(':', 1)
                return int(m) + int(s) / 60
            number = float(text)
            return number if math.isfinite(number) and number >= 0 else None
        except ValueError:
            return None
    return None


def build_games(team_rows):
    by = defaultdict(list)
    for r in team_rows:
        by[r['game_id']].append(r)
    games, skipped = [], 0
    for gid, rows in by.items():
        home = [r for r in rows if r.get('home') is True]
        away = [r for r in rows if r.get('home') is False]
        ok = (len(rows) == 2 and len(home) == 1 and len(away) == 1
              and home[0].get('pts') is not None and away[0].get('pts') is not None
              and str(home[0]['team_id']) == str(away[0]['opp_team_id'])
              and str(away[0]['team_id']) == str(home[0]['opp_team_id'])
              and home[0]['pts'] != away[0]['pts'])
        if not ok:
            skipped += 1
            continue
        games.append({'game_id': gid, 'date': str(home[0]['game_date']), 'home': str(home[0]['team_id']),
                      'away': str(away[0]['team_id']), 'margin': float(home[0]['pts']) - float(away[0]['pts'])})
    games.sort(key=lambda g: (g['date'], g['game_id']))
    return games, skipped


def build_appearances(player_rows):
    app = defaultdict(lambda: defaultdict(dict))
    unparsed = 0
    for r in player_rows:
        m = minutes(r.get('min'))
        if m is None:
            if sum(float(r.get(k) or 0) for k in ('pts', 'fga', 'fta', 'reb', 'ast', 'tov', 'stl', 'blk', 'pf')) == 0:
                continue
            unparsed += 1
        elif m <= 0:
            continue
        prod = sum(float(r.get(k) or 0) for k in ('pts', 'reb', 'ast'))
        app[r['game_id']][str(r['team_id'])][str(r['player_id'])] = (m, prod)
    return app, unparsed


def team_features(t, n, hist, last_team, present, margins):
    strength = sum(margins[t][-WINDOW:]) / len(margins[t][-WINDOW:])
    total = missing = 0.0
    for p, apps in hist[t].items():
        if last_team.get(p) != t:
            continue
        recent = [v for i, v in apps if i >= n - WINDOW and v is not None]
        if len(recent) < MIN_APPS:
            continue
        w = sum(recent) / len(recent)
        total += w
        if p not in present:
            missing += w
    return strength, (missing / total if total > 0 else 0.0)


def feature_rows(games, app, measure):
    margins = defaultdict(list)
    hist = defaultdict(lambda: defaultdict(list))
    last_team, rows, gaps = {}, [], 0
    for g in games:
        present = {s: app.get(g['game_id'], {}).get(g[s], {}) for s in ('home', 'away')}
        counts = {s: len(margins[g[s]]) for s in ('home', 'away')}
        if not present['home'] or not present['away']:
            gaps += 1
        elif min(counts.values()) >= MIN_PRIOR:
            f = {s: team_features(g[s], counts[s], hist, last_team, present[s], margins) for s in ('home', 'away')}
            rows.append({'game_id': g['game_id'], 'date': g['date'], 'margin': g['margin'],
                         'dS': f['home'][0] - f['away'][0], 'dA': f['home'][1] - f['away'][1],
                         'share_home': f['home'][1], 'share_away': f['away'][1]})
        for s, sign in (('home', 1), ('away', -1)):
            t = g[s]
            for p, (m, prod) in present[s].items():
                hist[t][p].append((counts[s], m if measure == 'minutes' else prod))
                last_team[p] = t
            margins[t].append(sign * g['margin'])
    return rows, gaps


def design(rows, with_a):
    cols = [np.ones(len(rows)), np.array([r['dS'] for r in rows])]
    if with_a:
        cols.append(np.array([r['dA'] for r in rows]))
    return np.column_stack(cols)


def fit(X, y):
    return np.linalg.lstsq(X, y, rcond=None)[0]


def ci(values):
    return [float(np.percentile(values, 2.5)), float(np.percentile(values, 97.5))]


def evaluate(train, test, rng=None):
    rng = np.random.default_rng(SEED) if rng is None else rng
    y_tr = np.array([r['margin'] for r in train])
    y_te = np.array([r['margin'] for r in test])
    b0, b1 = fit(design(train, False), y_tr), fit(design(train, True), y_tr)
    e0 = np.abs(y_te - design(test, False) @ b0)
    e1 = np.abs(y_te - design(test, True) @ b1)
    delta = e1 - e0
    boot_delta, boot_train, boot_test = [], [], []
    X_tr1, X_te1 = design(train, True), design(test, True)
    for _ in range(BOOTSTRAP):
        i = rng.integers(0, len(train), len(train))
        boot_train.append(fit(X_tr1[i], y_tr[i])[2])
        j = rng.integers(0, len(test), len(test))
        boot_delta.append(float(delta[j].mean()))
        boot_test.append(fit(X_te1[j], y_te[j])[2])
    c_test = float(fit(X_te1, y_te)[2])
    result = {
        'train_games': len(train), 'test_games': len(test),
        'coefficient_train_points_per_unit_share': float(b1[2]),
        'coefficient_train_ci95': ci(boot_train),
        'coefficient_test_alone_points_per_unit_share': c_test,
        'coefficient_test_alone_ci95': ci(boot_test),
        'points_per_10pp_missing_share_train': float(b1[2]) / 10,
        'test_mae_baseline': float(e0.mean()), 'test_mae_with_absence': float(e1.mean()),
        'test_mae_change': float(delta.mean()), 'test_mae_change_ci95': ci(boot_delta),
        'test_rmse_baseline': float(np.sqrt(np.mean((y_te - design(test, False) @ b0) ** 2))),
        'test_rmse_with_absence': float(np.sqrt(np.mean((y_te - design(test, True) @ b1) ** 2)))}
    checks = {'train_ci_excludes_zero_negative': result['coefficient_train_ci95'][1] < 0,
              'test_coefficient_same_sign': c_test < 0,
              'test_mae_improves_with_ci': result['test_mae_change_ci95'][1] < 0}
    result['checks'] = checks
    result['effect_supported'] = all(checks.values())
    return result


def read_rows(path):
    body = Path(path).read_bytes()
    return [json.loads(line) for line in body.splitlines() if line.strip()], hashlib.sha256(body).hexdigest()


def run(root=ROOT):
    root = Path(root)
    report = {'schema': SCHEMA, 'generated_at_utc': dt.datetime.now(dt.timezone.utc).isoformat(),
              'execution_ok': False, 'diagnostic_only': True, 'betting_release': False, 'model_changed': False,
              'method': ('Retrospective test. Baseline: home margin ~ a + b*(recent mean margin difference), last 10 team games. '
                         'Extension adds the difference of the rotation share missing in the game (regular players of the last 10 games '
                         'who did not play, weighted by their recent minutes or production). Fit on train season, evaluate on test season; '
                         'bootstrap 95% intervals, fixed seed.'),
              'limitations': [
                  'Absence is inferred from missing player log rows, not from official injury reports; rest, trades and coach decisions are not separated.',
                  'Regular means at least 3 appearances in the last 10 team games and last appearance for this team.',
                  'Baseline is a simple recent-margin model, not the paper model; the test shows whether absence share adds information, not a calibrated p.',
                  'Test season is the running season; small samples give wide intervals. min field is not a validated feature.',
                  'No betting release, no model change, no use in probabilities until reviewed.']}
    try:
        data, hashes = {}, {}
        for kind in ('team_game_logs', 'player_game_logs'):
            for season in (TRAIN_SEASON, TEST_SEASON):
                rows, digest = read_rows(root / kind / ('season=' + str(season) + '.jsonl'))
                data[(kind, season)], hashes[kind + '/season=' + str(season)] = rows, digest
        report['input_sha256'] = hashes
        report['results'] = {}
        per_season = {}
        for season in (TRAIN_SEASON, TEST_SEASON):
            games, skipped = build_games(data[('team_game_logs', season)])
            app, unparsed = build_appearances(data[('player_game_logs', season)])
            per_season[season] = (games, app)
            report.setdefault('data_quality', {})[str(season)] = {
                'games_used': len(games), 'games_skipped_invalid_pair': skipped,
                'player_rows': len(data[('player_game_logs', season)]), 'player_rows_min_unparsed': unparsed}
        for measure in MEASURES:
            parsed = all(report['data_quality'][str(s)]['player_rows_min_unparsed'] <= 0.1 * report['data_quality'][str(s)]['player_rows']
                         for s in (TRAIN_SEASON, TEST_SEASON))
            if measure == 'minutes' and not parsed:
                report['results'][measure] = {'status': 'min_field_not_parseable'}
                continue
            tr, gaps_tr = feature_rows(per_season[TRAIN_SEASON][0], per_season[TRAIN_SEASON][1], measure)
            te, gaps_te = feature_rows(per_season[TEST_SEASON][0], per_season[TEST_SEASON][1], measure)
            if len(tr) < 200 or len(te) < 30:
                report['results'][measure] = {'status': 'too_few_games', 'train_games': len(tr), 'test_games': len(te)}
                continue
            res = evaluate(tr, te)
            res.update(status='evaluated', games_without_player_rows=gaps_tr + gaps_te)
            report['results'][measure] = res
        report['execution_ok'] = True
    except Exception as exc:
        report['error'] = (type(exc).__name__ + ': ' + str(exc))[:800]
    REPORT.parent.mkdir(parents=True, exist_ok=True)
    REPORT.write_text(json.dumps(report, indent=2, allow_nan=False) + '\n')
    return report


if __name__ == '__main__':
    raise SystemExit(0 if run().get('execution_ok') else 1)
