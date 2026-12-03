"""Daily table of all computed offers with paper probability >= 65 percent, current price and the price needed for positive EV.
Reads only published report files; no new probabilities, no recommendation, no release."""
import datetime as dt
import json
import math
import re
import sys
from pathlib import Path
from zoneinfo import ZoneInfo

THRESHOLD = 0.65
TARGET_EV = 0.03
MARKET_NAMES = {'moneyline': 'Sieger inkl. OT', 'spread': 'Handicap', 'total': 'Gesamtpunkte'}


def read(root, path):
    return json.loads((Path(root) / path).read_text())


def stamp(value):
    t = dt.datetime.fromisoformat(value.replace('Z', '+00:00'))
    if t.tzinfo is None:
        raise ValueError('Timezone missing')
    return t


def finite(value):
    return type(value) in (int, float) and math.isfinite(value)


def label(offer, teams):
    market, side, line = offer['market'], offer['side'], offer.get('line')
    if market == 'moneyline':
        return teams[side]
    if market == 'spread':
        return teams[side] + ' ' + ('%+g' % line)
    return ('Ueber ' if side == 'over' else 'Unter ') + ('%g' % line)


def load(root):
    paper, index = read(root, 'paper_latest.json'), read(root, 'chat_index.json')
    if paper.get('execution_ok') is not True or index.get('execution_ok') is not True:
        raise ValueError('Upstream execution failed')
    header = {k: paper[k] for k in ('generated_at_utc', 'protocol')}
    if any(index.get(k) != header[k] for k in header):
        raise ValueError('Snapshot mismatch between paper_latest and chat_index')
    starts = {f['game_id']: f.get('start_time_utc') for f in paper.get('forecasts', [])}
    games = []
    for fixture in index['fixtures']:
        gid = fixture['game_id']
        if not re.fullmatch(r'002\d{7}', gid):
            raise ValueError('Invalid game id')
        context = read(root, 'chat/' + gid + '.json')
        if any(context.get(k) != header[k] for k in header):
            raise ValueError('Context snapshot mismatch')
        offers = []
        for path in context['market_pages']:
            if not re.fullmatch(r'reports/chat/' + gid + r'-markets-\d+\.json', path):
                raise ValueError('Unsafe market page path')
            page = read(root, path.removeprefix('reports/'))
            if any(page.get(k) != header[k] for k in header):
                raise ValueError('Market page snapshot mismatch')
            offers.extend(page['offers'])
        games.append({'game_id': gid, 'away': fixture['away'], 'home': fixture['home'], 'start_utc': starts.get(gid), 'offers': offers})
    return header, games


def build(root, now):
    header, games = load(root)
    rows, total_offers, computed, uncomputed, best_p = [], 0, 0, 0, None
    for game in games:
        teams = {'home': game['home'], 'away': game['away']}
        groups = {}
        for offer in game['offers']:
            total_offers += 1
            if offer.get('calculation_status') != 'computed_reference_only' or not finite(offer.get('p_experimental')):
                uncomputed += 1
                continue
            computed += 1
            p = offer['p_experimental']
            if best_p is None or p > best_p[0]:
                best_p = (p, game['away'] + '@' + game['home'], offer['market'], label(offer, teams))
            if p >= THRESHOLD:
                groups.setdefault((offer['market'], offer['side'], offer.get('line')), []).append(offer)
        try:
            tip = stamp(game['start_utc'])
            tip_text = tip.astimezone(ZoneInfo('Europe/Berlin')).strftime('%d.%m. %H:%M')
            started = tip <= now
        except (TypeError, AttributeError, ValueError):
            tip_text, started = 'unbekannt', False
        for (market, side, line), items in sorted(groups.items(), key=lambda kv: (kv[0][0], kv[0][1], -1e9 if kv[0][2] is None else kv[0][2])):
            ps = sorted({round(o['p_experimental'], 12) for o in items})
            p = items[0]['p_experimental']
            best = max(o['odds'] for o in items)
            ages = [(now - stamp(o['observed_at_utc'])).total_seconds() / 60 for o in items]
            rows.append({'game_id': game['game_id'], 'start_berlin': tip_text, 'started': started, 'game': game['away'] + ' bei ' + game['home'],
                         'market': market, 'selection': label(items[0], teams), 'line': line, 'p_paper': p, 'p_consistent': len(ps) == 1,
                         'best_odds': best, 'best_bookmakers': sorted({o['bookmaker'] for o in items if o['odds'] == best}),
                         'providers': len({o['bookmaker'] for o in items}),
                         'odds_needed_ev_above_zero': 1 / p, 'odds_needed_ev_target': (1 + TARGET_EV) / p,
                         'odds_minus_needed': best - 1 / p, 'ev_at_best_odds': p * best - 1,
                         'price_age_minutes_max': max(ages), 'price_time_known': all(o.get('price_timestamp_utc') is not None for o in items),
                         'rules_verified': all(o.get('rules_verified') is True for o in items),
                         'integer_line': line is not None and float(line).is_integer()})
    rows.sort(key=lambda r: (r['started'], -r['p_paper'], -r['ev_at_best_odds']))
    summary = {'offers_total': total_offers, 'offers_computed': computed, 'offers_not_computed': uncomputed,
               'selections_at_or_above_threshold': len(rows),
               'highest_computed_p': None if best_p is None else {'p': best_p[0], 'game': best_p[1], 'market': best_p[2], 'selection': best_p[3]}}
    return dict(header, schema='p65-table-v1', created_at_utc=now.isoformat(), betting_release=False, recommendation=None,
                threshold=THRESHOLD, target_ev=TARGET_EV, summary=summary, rows=rows,
                notes=['Paper probabilities are uncalibrated experimental values; no recommendation, no release.',
                       'Odds needed for EV above zero = 1/p; odds needed for the +3 percent target = 1.03/p.',
                       'Only offers actually returned by the sources; no complete alternative ladder is guaranteed.',
                       'Price time is unknown when the source carries no price timestamp; age counts from observation.'])


def pct(x):
    return ('%.1f' % (100 * x)).replace('.', ',') + ' %'


def num(x, digits=2):
    return ('%.*f' % (digits, x)).replace('.', ',')


def render(report):
    s = report['summary']
    lines = ['# Zeilen mit Papier-p mindestens 65 %', '',
             'Stand Berechnung: ' + report['generated_at_utc'] + ' UTC; Tabelle erzeugt: ' + report['created_at_utc'] + ' UTC.', '',
             'Berechnete Angebote: ' + str(s['offers_computed']) + ' von ' + str(s['offers_total']) + ' (nicht berechnet: ' + str(s['offers_not_computed']) + ').',
             'Papier-p ist unkalibriert; keine Empfehlung, keine Freigabe.', '']
    if s['highest_computed_p']:
        h = s['highest_computed_p']
        lines += ['Hoechstes berechnetes p im Bestand: ' + pct(h['p']) + ' (' + h['game'] + ', ' + MARKET_NAMES[h['market']] + ', ' + h['selection'] + ').', '']
    if not report['rows']:
        lines += ['**Keine Zeile erreicht 65 %.**', '']
    else:
        lines += ['| Beginn Berlin | Spiel | Markt | Auswahl | p Papier | Quote jetzt | Anbieter | Quote fuer EV > 0 | Abstand | Quote fuer +3 % EV | EV bei Quote | Stand / Hinweise |',
                  '|---|---|---|---|---:|---:|---|---:|---:|---:|---:|---|']
        for r in report['rows']:
            notes = []
            notes.append('Preiszeit unbekannt' if not r['price_time_known'] else 'Preiszeit bekannt')
            notes.append('Alter seit Abruf ' + str(int(r['price_age_minutes_max'])) + ' min')
            if not r['rules_verified']:
                notes.append('Regeln ungeprueft')
            if r['integer_line']:
                notes.append('Ganzzahllinie')
            if not r['p_consistent']:
                notes.append('p uneinheitlich')
            if r['started']:
                notes.append('begonnen')
            if r['providers'] == 1:
                notes.append('ein Anbieter')
            diff = r['odds_minus_needed']
            lines.append('| ' + ' | '.join([r['start_berlin'], r['game'], MARKET_NAMES[r['market']], r['selection'], pct(r['p_paper']),
                num(r['best_odds'], 3), ', '.join(r['best_bookmakers']) + ' (' + str(r['providers']) + ' Anbieter)',
                num(r['odds_needed_ev_above_zero'], 3), ('+' if diff >= 0 else '') + num(diff, 3),
                num(r['odds_needed_ev_target'], 3), ('+' if r['ev_at_best_odds'] >= 0 else '') + pct(r['ev_at_best_odds']), '; '.join(notes)]) + ' |')
        lines += ['', 'Abstand = beste Quote minus Quote fuer EV > 0; positiv heisst: Papier-EV positiv, bleibt aber unvalidiert.']
    lines += [''] + ['- ' + n for n in report['notes']] + ['']
    return '\n'.join(lines)


def main(root='reports', out=None):
    root = Path(root)
    out = Path(out) if out else root
    now = dt.datetime.now(dt.timezone.utc)
    try:
        report = build(root, now)
        body, ok = render(report), True
    except Exception as exc:
        report = {'schema': 'p65-table-v1', 'created_at_utc': now.isoformat(), 'execution_ok': False, 'betting_release': False, 'error': str(exc)[:400]}
        body, ok = '# Zeilen mit Papier-p mindestens 65 %\n\nTabelle nicht erzeugt: ' + report['error'] + '\n', False
    report['execution_ok'] = ok
    out.mkdir(parents=True, exist_ok=True)
    (out / 'p65_table.json').write_text(json.dumps(report, indent=2, ensure_ascii=False, allow_nan=False) + '\n')
    (out / 'p65_table.md').write_text(body + ('' if body.endswith('\n') else '\n'))
    return report


if __name__ == '__main__':
    sys.exit(0 if main().get('execution_ok') else 1)
