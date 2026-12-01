import datetime as dt
import json
import tempfile
import unittest
from pathlib import Path

import numpy as np

import personnel_backtest as pb


def synthetic(effect, seed, n_games, season, teams=8, players=10):
    rng = np.random.default_rng(seed)
    strength = rng.normal(0, 4, teams)
    minutes_profile = [34, 32, 30, 28, 26, 22, 18, 14, 10, 6]
    team_rows, player_rows = [], []
    day = dt.date(season - 1, 10, 25)
    gid = 0
    while gid < n_games:
        order = rng.permutation(teams)
        for k in range(0, teams, 2):
            if gid >= n_games:
                break
            h, a = int(order[k]), int(order[k + 1])
            share = {}
            for t in (h, a):
                out = rng.random(players) < 0.12
                share[t] = sum(m for m, o in zip(minutes_profile, out) if o) / sum(minutes_profile)
                for i in range(players):
                    if not out[i]:
                        player_rows.append({'season': season, 'game_id': '002%07d' % (season * 10000 + gid), 'player_id': 'T%dP%d' % (t, i),
                                            'team_id': str(t), 'game_date': day.isoformat(), 'min': float(minutes_profile[i]),
                                            'pts': 10, 'reb': 4, 'ast': 3})
            margin = 2 + strength[h] - strength[a] + effect * (share[h] - share[a]) + rng.normal(0, 11)
            hp = int(round(110 + margin / 2)); ap = int(round(110 - margin / 2))
            if hp == ap:
                hp += 1
            g = '002%07d' % (season * 10000 + gid)
            team_rows.append({'season': season, 'game_id': g, 'team_id': str(h), 'opp_team_id': str(a), 'game_date': day.isoformat(), 'home': True, 'pts': hp})
            team_rows.append({'season': season, 'game_id': g, 'team_id': str(a), 'opp_team_id': str(h), 'game_date': day.isoformat(), 'home': False, 'pts': ap})
            gid += 1
        day += dt.timedelta(days=1)
    return team_rows, player_rows


def rows_for(effect, train_n=1000, test_n=400):
    out = {}
    for season, n, seed in ((2026, train_n, 1), (2027, test_n, 2)):
        t, p = synthetic(effect, seed + (0 if effect else 10), n, season)
        out[season] = (pb.build_games(t)[0], pb.build_appearances(p)[0])
    return out


class BacktestTests(unittest.TestCase):
    def test_minutes_parser(self):
        self.assertEqual(pb.minutes('34:30'), 34.5)
        self.assertEqual(pb.minutes(12), 12.0)
        self.assertEqual(pb.minutes('7.5'), 7.5)
        for bad in (None, True, 'x', float('nan'), -1):
            self.assertIsNone(pb.minutes(bad))

    def test_invalid_game_pairs_are_skipped(self):
        base = [{'game_id': 'a', 'team_id': '1', 'opp_team_id': '2', 'game_date': '2026-11-01', 'home': True, 'pts': 100},
                {'game_id': 'a', 'team_id': '2', 'opp_team_id': '1', 'game_date': '2026-11-01', 'home': False, 'pts': 99},
                {'game_id': 'b', 'team_id': '1', 'opp_team_id': '2', 'game_date': '2026-11-02', 'home': True, 'pts': 100},
                {'game_id': 'b', 'team_id': '2', 'opp_team_id': '1', 'game_date': '2026-11-02', 'home': False, 'pts': 100},
                {'game_id': 'c', 'team_id': '1', 'opp_team_id': '2', 'game_date': '2026-11-03', 'home': True, 'pts': 100}]
        games, skipped = pb.build_games(base)
        self.assertEqual((len(games), skipped), (1, 2))
        self.assertEqual(games[0]['margin'], 1.0)

    def test_missing_regular_and_traded_player(self):
        margins = {'1': [3.0] * 10}
        hist = {'1': {'p1': [(i, 30.0) for i in range(10)], 'p2': [(i, 20.0) for i in range(10)], 'p3': [(i, 10.0) for i in range(10)]}}
        from collections import defaultdict
        h = defaultdict(lambda: defaultdict(list)); h['1'].update(hist['1'])
        last = {'p1': '1', 'p2': '1', 'p3': '9'}
        strength, share = pb.team_features('1', 10, h, last, {'p2'}, margins)
        self.assertEqual(strength, 3.0)
        self.assertAlmostEqual(share, 30.0 / 50.0)

    def test_effect_is_detected_when_present(self):
        data = rows_for(-30.0)
        tr, _ = pb.feature_rows(data[2026][0], data[2026][1], 'minutes')
        te, _ = pb.feature_rows(data[2027][0], data[2027][1], 'minutes')
        res = pb.evaluate(tr, te)
        self.assertLess(res['coefficient_train_ci95'][1], 0)
        self.assertTrue(res['effect_supported'])

    def test_no_effect_is_not_supported(self):
        data = rows_for(0.0)
        tr, _ = pb.feature_rows(data[2026][0], data[2026][1], 'minutes')
        te, _ = pb.feature_rows(data[2027][0], data[2027][1], 'minutes')
        res = pb.evaluate(tr, te)
        self.assertFalse(res['effect_supported'])

    def test_full_run_writes_report_without_release_flags(self):
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp) / 'data'
            for season, n, seed in ((2026, 900, 1), (2027, 300, 2)):
                t, p = synthetic(-30.0, seed, n, season)
                for kind, rows in (('team_game_logs', t), ('player_game_logs', p)):
                    path = root / kind / ('season=%d.jsonl' % season)
                    path.parent.mkdir(parents=True, exist_ok=True)
                    path.write_text(''.join(json.dumps(r) + '\n' for r in rows))
            old = pb.REPORT
            pb.REPORT = Path(tmp) / 'report.json'
            try:
                report = pb.run(root)
            finally:
                pb.REPORT = old
            self.assertTrue(report['execution_ok'])
            self.assertIs(report['betting_release'], False)
            self.assertIs(report['model_changed'], False)
            self.assertEqual(report['results']['minutes']['status'], 'evaluated')


if __name__ == '__main__':
    unittest.main()
