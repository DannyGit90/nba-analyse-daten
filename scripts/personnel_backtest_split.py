"""Walk-forward variant of the personnel backtest. Diagnostic only; no model change, no release."""
import datetime as dt
import json
from pathlib import Path

import personnel_backtest as pb

REPORT = Path('reports/personnel_backtest_split.json')
TRAIN_SHARE = 0.6


def analyse(games26, app26, games27, app27):
    out = {}
    for measure in pb.MEASURES:
        rows26, _ = pb.feature_rows(games26, app26, measure)
        rows27, _ = pb.feature_rows(games27, app27, measure)
        cut = int(len(rows26) * TRAIN_SHARE)
        first, second = rows26[:cut], rows26[cut:]
        if len(first) < 200 or len(second) < 100 or len(rows27) < 30:
            out[measure] = {'status': 'too_few_games'}
            continue
        out[measure] = {
            'status': 'evaluated',
            'primary_train_first_60pct_2026_test_last_40pct_2026': pb.evaluate(first, second),
            'final_holdout_train_2026_test_2027': pb.evaluate(rows26, rows27)}
    return out


def run(root=pb.ROOT):
    root = Path(root)
    report = {'schema': 'personnel-backtest-split-v1', 'generated_at_utc': dt.datetime.now(dt.timezone.utc).isoformat(),
              'execution_ok': False, 'diagnostic_only': True, 'betting_release': False, 'model_changed': False,
              'preregistered_rule': ('Primary decision: chronological split inside 2026 (first 60 percent of games train, last 40 percent test). '
                                     'Effect counts as supported only if (1) the train coefficient interval lies below zero, (2) the interval of the coefficient '
                                     'fitted on the held-out part also lies below zero, (3) held-out RMSE improves, and (4) the 2027 holdout coefficient is negative. '
                                     'Rule fixed before the first run on real data; no tuning of window or thresholds afterwards.'),
              'limitations': ['Same limitations as personnel_backtest.py: absence inferred from player logs, simple baseline, no calibrated p.']}
    try:
        loaded = {}
        for season in (pb.TRAIN_SEASON, pb.TEST_SEASON):
            team, _ = pb.read_rows(root / 'team_game_logs' / ('season=' + str(season) + '.jsonl'))
            player, _ = pb.read_rows(root / 'player_game_logs' / ('season=' + str(season) + '.jsonl'))
            loaded[season] = (pb.build_games(team)[0], pb.build_appearances(player)[0])
        report['results'] = analyse(loaded[pb.TRAIN_SEASON][0], loaded[pb.TRAIN_SEASON][1],
                                    loaded[pb.TEST_SEASON][0], loaded[pb.TEST_SEASON][1])
        for res in report['results'].values():
            if res.get('status') == 'evaluated':
                primary = res['primary_train_first_60pct_2026_test_last_40pct_2026']
                holdout = res['final_holdout_train_2026_test_2027']
                res['primary_checks'] = {
                    'train_ci_below_zero': primary['coefficient_train_ci95'][1] < 0,
                    'heldout_ci_below_zero': primary['coefficient_test_alone_ci95'][1] < 0,
                    'heldout_rmse_improves': primary['test_rmse_with_absence'] < primary['test_rmse_baseline'],
                    'holdout_2027_coefficient_negative': holdout['coefficient_test_alone_points_per_unit_share'] < 0}
                res['effect_supported'] = all(res['primary_checks'].values())
        report['execution_ok'] = True
    except Exception as exc:
        report['error'] = (type(exc).__name__ + ': ' + str(exc))[:800]
    REPORT.parent.mkdir(parents=True, exist_ok=True)
    REPORT.write_text(json.dumps(report, indent=2, allow_nan=False) + '\n')
    return report


if __name__ == '__main__':
    raise SystemExit(0 if run().get('execution_ok') else 1)
