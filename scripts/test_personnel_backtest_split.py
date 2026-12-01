import json
import tempfile
import unittest
from pathlib import Path

import personnel_backtest_split as ps
from test_personnel_backtest import synthetic


def write(root, effect):
    for season, n, seed in ((2026, 1100, 1), (2027, 400, 2)):
        t, p = synthetic(effect, seed, n, season)
        for kind, rows in (('team_game_logs', t), ('player_game_logs', p)):
            path = Path(root) / kind / ('season=%d.jsonl' % season)
            path.parent.mkdir(parents=True, exist_ok=True)
            path.write_text(''.join(json.dumps(r) + '\n' for r in rows))


class SplitTests(unittest.TestCase):
    def run_split(self, effect):
        with tempfile.TemporaryDirectory() as tmp:
            write(Path(tmp) / 'data', effect)
            old = ps.REPORT
            ps.REPORT = Path(tmp) / 'split.json'
            try:
                return ps.run(Path(tmp) / 'data')
            finally:
                ps.REPORT = old

    def test_effect_is_supported_when_present(self):
        report = self.run_split(-30.0)
        self.assertTrue(report['execution_ok'])
        self.assertIs(report['betting_release'], False)
        self.assertIs(report['model_changed'], False)
        self.assertTrue(report['results']['minutes']['effect_supported'])

    def test_null_effect_is_not_supported(self):
        report = self.run_split(0.0)
        self.assertFalse(report['results']['minutes']['effect_supported'])


if __name__ == '__main__':
    unittest.main()
