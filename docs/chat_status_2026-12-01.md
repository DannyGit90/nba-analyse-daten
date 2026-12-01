# Chat-Statusnotiz 01.12.2026 (nur Dokumentation)

Keine Wettempfehlung, keine Modelländerung, keine Freigabe. money_betting_released und betting_release bleiben false.

## Fenster und Quellen
- Fenster: 01.12.2026 09:09 bis 02.12.2026 09:09 (Europe/Berlin), 8 noch nicht begonnene Spiele.
- Gelesen: CHAT_PROTOCOL.md v1.11, reports/paper_latest.json und paper_evaluation.json (Stand 2026-12-01T07:47 UTC, season-prior10-paper-v1), chat_index.json, market_coverage.json, Spiel-/Marktseiten, calibration_audit.json, season_prior_test.json, model_summary.json (Stand 2026-11-17).
- Offizieller NBA-Injury-Report 30.11.2026 21:00 ET, Covers-Einzelseiten (Preise je Anbieter), ESPN-Referenz (DraftKings, Preisstand unbekannt).

## Ergebnis
Keine Empfehlung, keine Farbe. Fuenf Papierkandidaten (Sieger CLE, GSW, HOU; Handicap MEM +5,5, CHI +8,5) erfuellen den 65-%-Filter nur als unvalidierter Papierwert. Es fehlt eine eigene, vom Modell unabhaengige p-Schaetzung mit Personalbezug. MEM +5,5 und GSW Sieger sind durch den Personalstand (MEM: fuenf Rotationsspieler out; GSW: Curry out) praktisch widerlegt.

## Kalibrierung (Diagnose, keine Echtpruefung)
- Basismodell NBA-Ridge-GH-1, 19.024 Prognosen seit 2010: Band 60-80 %: Modell 68,7 %, Trefferquote 71,0 % (n=6897).
- Saison 2027 bisher (156 Spiele): Band 60-80 %: 70,2 % vs 74,5 % (n=47); ueber 80 %: 87,7 % vs 65,2 % (n=23), davon 19 Spiele mit mindestens einem Team unter 10 Vorspielen.
- Sigmoid-Kalibrator ohne Nutzen (correction_proven=false). season-prior10 nur auf 2018-2023 gewaehlt, repair_validated=false.
- Archivierte Papierprognosen (98 Spiele): Band 65-70 %: 54,5 % (n=22); zu klein fuer eine Aussage.
- Keine Kalibrierung fuer Handicap-/Total-Linienwahrscheinlichkeiten, keine quantifizierte Personalkorrektur.

## Offen
- Eigene p-Grundlage inkl. Personal; Echtpruefung braucht laufende prospektive Spiele (bei n=100 etwa +/-9 Prozentpunkte Unsicherheit).
- Covers-Parser im Chatindex scheiterte (Fehler: Date/team/table format did not match), die Seiten selbst enthalten Tabellen mit Anbieternamen.
- Houston-Injury-Report lag nicht vor; MIN @ POR ohne Quoten auf Covers; GSW-Seite aelter.
- Ganzzahlige Linien (z. B. +5,0, +8,0) sind vom Halbpunktrechner nicht bewertbar.
