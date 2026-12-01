import datetime as dt
import unittest

from covers_review import parse


class ZeroPaddedTitleDayTests(unittest.TestCase):
    """Synthetic HTML; Covers pads single-digit days in titles, e.g. December 01, 2026."""
    def setUp(self):
        self.now = dt.datetime(2026, 12, 1, 12, tzinfo=dt.timezone.utc)
        self.f = {'game_id': '0022600319', 'home': 'CLE', 'away': 'IND',
                  'start_time_utc': '2026-12-02T00:00:00Z'}
        self.url = 'https://www.covers.com/sport/basketball/nba/matchup/388805/odds'

    def page(self, day):
        html = f'<title>Pacers vs Cavaliers Odds & Betting Lines For December {day}, 2026 - NBA</title>'
        for market, columns, values in [
                ('Spread', ('IND', 'CLE'), ('+3.5 -110', '-3.5 -106')),
                ('Total', ('OVER', 'UNDER'), ('o237.5 -110', 'u237.5 -110')),
                ('Moneyline', ('IND', 'CLE'), ('+125', '-148'))]:
            html += f'<h2>{market}</h2><h2>Odds Comparison</h2><table><tr><th>ALL BOOKS</th><th>{columns[0]}</th><th>{columns[1]}</th></tr>'
            html += f'<tr><td><img alt="DraftKings logo"></td><td>{values[0]}</td><td>{values[1]}</td></tr></table>'
        return html

    def test_zero_padded_day_is_accepted(self):
        rows, rejected = parse(self.page('01'), self.f, self.url, self.now)
        self.assertEqual((len(rows), rejected), (6, 0))

    def test_unpadded_day_still_accepted(self):
        rows, rejected = parse(self.page('1'), self.f, self.url, self.now)
        self.assertEqual((len(rows), rejected), (6, 0))

    def test_other_day_still_rejected(self):
        with self.assertRaises(ValueError):
            parse(self.page('02'), self.f, self.url, self.now)


if __name__ == '__main__':
    unittest.main()
