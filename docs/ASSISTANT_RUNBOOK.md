# Assistenten-Runbook und Projektlandkarte (Stand 01.12.2026, nur Dokumentation)

Diese Datei ersetzt weder CHAT_PROTOCOL.md noch Freigaben. Sie hält fest, was bei einem neuen Chat nicht verloren gehen darf.

## Lesereihenfolge bei START/CHECK
1. CHAT_PROTOCOL.md (zentrale Arbeitsanweisung; zuletzt geändert am 19.11.2026). Das Protokoll ist lang und wird beim Abruf am Ende abgeschnitten; nicht überschreiben, ohne den vollständigen Inhalt zu haben.
2. reports/paper_latest.json, reports/paper_evaluation.json, reports/chat_index.json, reports/market_coverage.json, Spielseiten reports/chat/<game_id>.json und -markets-N.json.
3. reports/injury/latest.json (offizieller NBA-Injury-Report, roh; Abschnitt NOT YET SUBMITTED heißt: noch nicht eingereicht).
4. Diese Datei.

## Rollen und Regeln
- Der Assistent im Chat ist für GitHub zuständig (lesen, Dateien schreiben, Änderungen anstoßen). Der Nutzer programmiert nicht und pflegt keine Dateien. Ton: Du-Form, kurz, ergebnisorientiert.
- Änderungen am Repository nur nach gesonderter Bestätigung mit vollständigem Text. Keine Änderung an Modellparametern, Sperren und Freigaben (money_betting_released und betting_release bleiben false). Keine Wettabgabe. Keine erfundenen Wahrscheinlichkeiten.
- Auftrag: bewerten und analysieren (Sieger inkl. Verlängerung, Handicap, Gesamtpunkte). Farben nur mit geeignetem eigenem p ab 65 % und positivem EV.

## Werkzeuge und Anstoßen von Läufen
- GitHub-Connector (github_mcp_direct): lesen, create_or_update_file, push_files. Es gibt kein Werkzeug, um einen Workflow direkt zu starten.
- Anstoßen über Commits auf main: paper-monitor.yml hat einen push-Trigger auf u. a. scripts/covers_review.py, daily_review.py, reference_import.py, research_packet.py, finalize_market_reports.py und die zugehörigen Tests. Außerdem läuft er planmäßig alle vier Stunden und nach jedem Lauf von nba-store.yml.
- injury-review.yml läuft planmäßig (cron 20,50 16-23,0-3 UTC) und speichert die offiziellen NBA-Personalberichte unter reports/injury/.
- Erfolg zeigt sich an neuen Bot-Commits (list_commits) und den neu erzeugten Berichten (chat_index.json: source_errors, actual_offer_count).

## Projektlandkarte
Datenfluss: externe DuckDB (basketball-data.billmill.org/nba/nba.duckdb) -> nba-store.yml (sechs Läufe täglich) -> data/nba (versionierte JSONL-Tabellen mit Manifest) -> paper-monitor.yml -> Prognosen -> Preise -> Berichte.

- **Quellenbestand data/nba:** team_game_logs (aktuelle und vier vorige Saisons), player_game_logs (aktuelle und vorige Saison), rosters_daily und schedule (aktuelle Saison), team_seasons, players.jsonl, manifest.json. Keine Play-by-play, keine historische Injury-/Quotenabdeckung. Das min-Feld ist nicht als validiertes Merkmal freigegeben (docs/nba-source-store-v1.md).
- **Prognose:** scripts/research_packet.py erzeugt die Papierprognosen (Modell season-prior10-paper-v1) und reports/paper_distribution.json (empirische Fehlerverteilung für Handicap-/Total-p). Archiv der Vorabprognosen: paper_log/ (nie löschen, überschreiben oder rückdatieren).
- **Preise:** scripts/covers_review.py (Einzelseiten je Spiel, Anbieternamen), reference_import.py, espn_line_import.py (Fallback), daily_review.py (Berechnung), finalize_market_reports.py und audit_market_reports.py. Ausgabe: reports/chat_index.json, reports/chat/<game_id>.json, -markets-N.json, -coverage.json, reports/market_coverage.json. Ganzzahlige Linien sind gesperrt (scripts/push_pricing.py, docs/push-pricing-v1.md, experimentell).
- **Personal:** injury_review.py, personnel_records.py, personnel_identity*.py -> reports/injury/latest.json, players_latest.json, identities_latest.json. analysis_personnel.py und player_role_profiles.py (team-analysis.yml) -> reports/analysis/team/<run>/ mit bewusst keiner Wirkung (scenario_weights null, impact_quantified false).
- **Prüfung:** evaluate_paper.py -> reports/paper_evaluation.json (prospektive Kalibrierung), check_paper_health.py, pipeline_readiness.py, probability_profile.py, winner_outcome_audit.py. Basismodell NBA-Ridge-GH-1: reports/model_summary.json, model_state.json, model_test.json, calibration_audit.json, season_prior_test.json.
- **Workflows (.github/workflows):** paper-monitor, nba-store, injury-review, team-analysis, paper-forecast-selection, audit-calibration, test-model, test-season-prior und diverse Probe-/Testläufe.

## Erledigt am 01.12.2026
- Covers-Abruf repariert: Der Parser suchte 'December 1, 2026', Covers schreibt 'December 01, 2026' (Tage 1-9). Commit 091cc8a. Lauf 14:08 UTC: 432 Angebote (54 je Spiel, 9 Anbieter), source_errors leer, 428 berechnet, 4 ganzzahlige Linien gesperrt.
- docs/chat_status_2026-12-01.md (Kalibrierungsbefunde und Papierkandidaten).
- scripts/test_covers_title_day.py ist nicht in paper-monitor.yml eingebunden.

## Kalibrierungsstand (Diagnose, keine Freigabe)
- NBA-Ridge-GH-1: Sieger-p im Band 60-80 % historisch gut (19.024 Prognosen: Modell 68,7 %, Trefferquote 71,0 %). Über 80 % und früh in der Saison zu hoch (2027: 87,7 % vs 65,2 %, n=23). Sigmoid-Kalibrator ohne Nutzen; season-prior10 nicht validiert (repair_validated false).
- Keine Kalibrierung für Handicap-/Total-Linienwahrscheinlichkeiten; keine quantifizierte Personalkorrektur.

## Offene Aufgaben (nach Priorität)
1. Personalwirkung rückwirkend testen: Mit player_game_logs und rosters_daily (aktuelle und vorige Saison) prüfen, ob die Abwesenheit von Spielern (Anteil an Minuten bzw. Beiträgen) die Modellresiduen out-of-sample erklärt. Nur ein getesteter Zusammenhang darf in ein eigenes p eingehen (Protokoll: keine frei gewählten Abschläge).
2. Handicap-/Total-Linienkalibrierung rückwirkend gegen tatsächliche Ergebnisse.
3. Neue Tests in paper-monitor.yml einbinden.
4. Eigene p-Schätzung mit offengelegter Methode getrennt vom Modell, erst nach 1 und 2.
