# Ausgabe-Vorgabe Tagesende (Nutzervorgabe)

Stand: 2026-12-05. Gilt bei START, CHECK und Tagesabschluss zusaetzlich zu CHAT_PROTOCOL.md.

## Regel

Am Ende des Tages nur Wetten ausgeben, bei denen MEIN eigenes p (das des Assistenten) mindestens 65 Prozent betraegt.

- Nicht das Modell-p (season-prior10-paper-v1), nicht Papier-p, nicht Marktwerte (1/Quote, entmargt).
- Eigenes p nur mit offengelegtem Verfahren (Daten, Methode, Annahmen, Unsicherheit, Validierungsstand). Keine erfundenen Prozente, keine frei gewaehlten Personalabschlaege.
- Gibt es kein belegbares eigenes p, steht in der Tabelle "keine" und der konkrete Grund.

## Tabelle

| Spiel | Markt und Linie | Quote und Anbieter | Mein p | Faire Quote (1 / p) | EV (p * Quote - 1) |
|---|---|---|---|---|---|

- Faire Quote und EV stehen direkt neben jeder Wette.
- Modell-p darf nur getrennt davon stehen und muss als Modell-p gekennzeichnet sein.
- Keine Wettabgabe, keine Freigabe, keine Farbe ohne bestandene Filter laut CHAT_PROTOCOL.md.

## Offener Punkt

Ein eigenes Verfahren auf Spielerebene (Minuten und Wirkung je Spieler aus den Spielerlogs, Team-Rating fuer den heutigen Kader, Linien-p, Backtest auf abgeschlossene Spiele) ist geplant, aber noch nicht gebaut und nicht validiert. Bis dahin gilt: kein eigenes p, keine Tabellenzeile.
