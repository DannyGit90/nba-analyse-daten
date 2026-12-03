import datetime as dt
import json
import tempfile
import unittest
from pathlib import Path

import p65_table as pt

HEADER = {'generated_at_utc': '2026-12-03T11:57:56+00:00', 'protocol': 'season-prior10-paper-v1'}
COMPUTED = 'computed_reference_only'
NOW = dt.datetime(2026, 12, 3, 15, 50, tzinfo=dt.timezone.utc)


def offer(market, side, line, book, odds, p, status=COMPUTED):
    return {'game_id': '0022600340', 'market': market, 'side': side, 'line': line, 'odds': odds, 'bookmaker': book,
            'observed_at_utc': '2026-12-03T11:58:05+00:00', 'price_timestamp_utc': None, 'rules_verified': False,
            'p_experimental': p, 'calculation_status': status}


def write(root, offers, protocol='season-prior10-paper-v1'):
    root = Path(root)
    (root / 'chat').mkdir(parents=True)
    paper = dict(HEADER, execution_ok=True, forecasts=[{'game_id': '0022600340', 'start_time_utc': '2026-12-04T03:00:00+00:00'}])
    index = dict(HEADER, execution_ok=True, protocol=protocol, fixtures=[{'game_id': '0022600340', 'away': 'UTA', 'home': 'POR'}])
    context = dict(HEADER, market_pages=['reports/chat/0022600340-markets-0.json'])
    (root / 'paper_latest.json').write_text(json.dumps(paper))
    (root / 'chat_index.json').write_text(json.dumps(index))
    (root / 'chat' / '0022600340.json').write_text(json.dumps(context))
    (root / 'chat' / '0022600340-markets-0.json').write_text(json.dumps(dict(HEADER, offers=offers)))


class P65TableTests(unittest.TestCase):
    def test_threshold_is_inclusive_and_prices_are_derived(self):
        with tempfile.TemporaryDirectory() as tmp:
            write(tmp, [offer('moneyline', 'home', None, 'BetMGM', 1.40, 0.77), offer('moneyline', 'home', None, 'FanDuel', 1.45, 0.77),
                        offer('total', 'under', 224.5, 'BetMGM', 1.93, 0.6499), offer('total', 'over', 230.5, 'BetMGM', 2.0, 0.65),
                        offer('spread', 'home', -10.5, 'BetMGM', 1.95, None, 'not_computed')])
            report = pt.build(tmp, NOW)
        self.assertEqual([r['selection'] for r in report['rows']], ['POR', 'Ueber 230.5'])
        first = report['rows'][0]
        self.assertEqual(first['best_odds'], 1.45)
        self.assertEqual(first['best_bookmakers'], ['FanDuel'])
        self.assertAlmostEqual(first['odds_needed_ev_above_zero'], 1 / 0.77)
        self.assertAlmostEqual(first['odds_needed_ev_target'], 1.03 / 0.77)
        self.assertAlmostEqual(first['ev_at_best_odds'], 0.77 * 1.45 - 1)
        self.assertEqual(report['summary']['offers_not_computed'], 1)
        self.assertIs(report['betting_release'], False)
        self.assertIsNone(report['recommendation'])

    def test_empty_result_is_stated_with_highest_p(self):
        with tempfile.TemporaryDirectory() as tmp:
            write(tmp, [offer('moneyline', 'home', None, 'BetMGM', 1.40, 0.5)])
            report = pt.build(tmp, NOW)
        self.assertEqual(report['rows'], [])
        text = pt.render(report)
        self.assertIn('Keine Zeile erreicht 65 %', text)
        self.assertIn('50,0 %', text)

    def test_snapshot_mismatch_is_reported_not_hidden(self):
        with tempfile.TemporaryDirectory() as tmp:
            write(tmp, [offer('moneyline', 'home', None, 'BetMGM', 1.40, 0.8)], protocol='other')
            report = pt.main(tmp, Path(tmp) / 'out')
            self.assertFalse(report['execution_ok'])
            self.assertIn('Tabelle nicht erzeugt', (Path(tmp) / 'out' / 'p65_table.md').read_text())


if __name__ == '__main__':
    unittest.main()
