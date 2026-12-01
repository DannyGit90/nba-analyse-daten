# Assistenten-Runbook (Arbeitsweise und Stand, nur Dokumentation)

Zweck: Diese Datei haelt fest, was bei einem neuen Chat nicht verloren gehen darf. Sie ersetzt weder CHAT_PROTOCOL.md noch Freigaben. Bei START/CHECK zuerst CHAT_PROTOCOL.md lesen, danach diese Datei.

## Rollen
- Der Assistent im Chat ist fuer GitHub zustaendig (lesen, Dateien schreiben, Aenderungen anstossen). Der Nutzer programmiert nicht und pflegt keine Dateien.
- Aenderungen am Repository nur nach gesonderter Bestaetigung mit vollstaendigem Text. Keine Aenderung an Modellparametern, Sperren, Freigaben (money_betting_released, betting_release bleiben false) und keine Wettabgabe.

## Werkzeuge und Anstossen von Laeufen
- GitHub-Connector (github_mcp_direct): Dateien lesen, create_or_update_file, push_files. Es gibt kein Werkzeug, um einen Workflow direkt zu starten (kein workflow_dispatch).
- Anstossen geschieht ueber Commits auf main: paper-monitor.yml hat einen push-Trigger auf u. a. scripts/covers_review.py, daily_review.py, reference_import.py, research_packet.py und die zugehoerigen Tests. Ein Commit auf diese Pfade startet den Lauf automatisch.
- injury-review.yml laeuft planmaessig (cron 20,50 16-23,0-3 UTC) und speichert offizielle NBA-Personalberichte unter reports/injury/. Diese Berichte bei START/CHECK lesen.
- Ob ein Lauf erfolgreich war, zeigt sich an den neuen Bot-Commits (list_commits) und den neu erzeugten Berichten (chat_index.json: source_errors, actual_offer_count).

## Erledigt am 01.12.2026
- Covers-Abruf: Ursache war die Titelpruefung in scripts/covers_review.py (Covers schreibt 'December 01, 2026', der Parser suchte 'December 1, 2026'; betraf alle Tage 1-9). Behoben mit Commit 091cc8a. Ergebnis im Lauf 2026-12-01T14:08 UTC: 432 Angebote (54 je Spiel, mit Anbieternamen), source_errors leer.
- docs/chat_status_2026-12-01.md (Kalibrierungsbefunde und Papierkandidaten).
- Neue Testdatei scripts/test_covers_title_day.py wird vom Workflow nicht ausgefuehrt (nicht in paper-monitor.yml aufgelistet).

## Offene Programmluecken
- Keine Kalibrierung fuer Handicap-/Total-Linienwahrscheinlichkeiten.
- Keine quantifizierte, getestete Personalkorrektur (Modell kennt keine Ausfaelle).
- Prospektive Validierung laeuft nur ueber archivierte Papierprognosen; bei n=100 etwa +/-9 Prozentpunkte Unsicherheit.
- Ganzzahl-/Viertellinien nicht bewertbar (Halbpunktrechner).
- Neue Preise stammen aus Covers mit Anbieternamen; Zeitstempel der Preise bleiben unbekannt.

## Kalibrierungsstand (Diagnose, keine Freigabe)
- Basismodell NBA-Ridge-GH-1: Sieger-p im Band 60-80 % historisch gut (19.024 Prognosen: Modell 68,7 %, Trefferquote 71,0 %). Ueber 80 % und frueh in der Saison zu hoch. Sigmoid-Kalibrator ohne Nutzen, season-prior10 nicht validiert.
