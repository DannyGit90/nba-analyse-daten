import datetime as dt
import json
import tempfile
import unittest
from pathlib import Path

import numpy as np

import personnel_backtest_total as pt


def synthetic(effect, seed, n_games, season, teams=8, players=10):
    rng = np.random.default_rng(seed)
    strength = rng.normal(0, 4, teams)
    prof = [34, 32, 30, 28, 26, 22, 18, 14, 10, 6]
    pts_prof = [24, 20, 16, 14, 12, 9, 7, 5, 3, 1]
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
            g = '002%07d' % (season * 10000 + gid)
            for t in (h, a):
                out = rng.random(players) < 0.12
                share[t] = sum(p for p, o in zip(pts_prof, out) if o) / sum(pts_prof)
                for i in range(players):
                    if not out[i]:
                        player_rows.append({'game_id': g, 'player_id': 'T%dP%d' % (t, i), 'team_id': str(t), 'min': float(prof[i]), 'pts': pts_prof[i]})
            total = 222 + strength[h] + strength[a] + effect * (share[h] + share[a]) + rng.normal(0, 14)
            hp = int(round(total / 2 + rng.normal(0, 3)))
            ap = int(round(total - hp))
            team_rows.append({'game_id': g, 'team_id': str(h), 'opp_team_id': str(a), 'game_date': day.isoformat(), 'home': True, 'pts': hp})
            team_rows.append({'game_id': g, 'team_id': str(a), 'opp_team_id': str(h), 'game_date': day.isoformat(), 'home': False, 'pts': ap})
            gid += 1
        day += dt.timedelta(days=1)
    return team_rows, player_rows


def run_case(effect):
    with tempfile.TemporaryDirectory() as tmp:
        root = Path(tmp) / 'data'
        for season, n, seed in ((2026, 1100, 1), (2027, 400, 2)):
            t, p = synthetic(effect, seed, n, season)
            for kind, rows in (('team_game_logs', t), ('player_game_logs', p)):
                path = root / kind / ('season=%d.jsonl' % season)
                path.parent.mkdir(parents=True, exist_ok=True)
                path.write_text(''.join(json.dumps(r) + '\n' for r in rows))
        old = pt.REPORT
        pt.REPORT = Path(tmp) / 'report.json'
        try:
            return pt.run(root)
        finally:
            pt.REPORT = old


class TotalBacktestTests(unittest.TestCase):
    def test_effect_is_supported_when_present(self):
        report = run_case(-40.0)
        self.assertTrue(report['execution_ok'])
        self.assertIs(report['betting_release'], False)
        self.assertIs(report['model_changed'], False)
        self.assertTrue(report['results']['minutes']['effect_supported'])

    def test_null_effect_is_not_supported(self):
        report = run_case(0.0)
        self.assertFalse(report['results']['minutes']['effect_supported'])
        self.assertFalse(report['results']['points']['effect_supported'])


if __name__ == '__main__':
    unittest.main()
