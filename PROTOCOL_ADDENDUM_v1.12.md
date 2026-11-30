# NBA-Protokoll Zusatz v1.12 (ENTWURF, nur wirksam nach Merge und Verweis im Hauptprotokoll)

Zweck: Das Protokoll v1.11 erlaubt ein 'offengelegtes geeignetes Schätzverfahren' für eigenes p, nennt aber keines. Dieser Zusatz legt eines fest. Er ändert keine Modellparameter, keine Freigaben und keine Schutzregeln.

## 1. Eigenes Linien-p mit Bandbreite
- Für jede Wette darf ein eigenes p als Bandbreite (untere/obere Grenze) geschätzt werden. Dokumentieren: Daten, Methode, Annahmen, Unsicherheit, Validierungsstand 'ungeprüft'.
- Grundlage: Modellmarge und Modelltotal samt exportierter Vorwärtsfehlerverteilung (Halbpunktrechner), Teamform und Ruhe/Reise aus den Spielseiten, Rolle und Minuten ausfallender oder fraglicher Spieler, Matchup.
- Personal: Einsatz-/Ausfallszenarien als Bandbreite. Keine erfundenen Einzelgewichte. Die Szenarien werden vor dem Preisvergleich festgehalten.
- Der 65-%-Filter gilt für die UNTERGRENZE der Bandbreite. EV und Farbe werden mit der Untergrenze berechnet.

## 2. Preis und Markt
- Marktpreise, 1/q und Marktlinien erzeugen weiterhin KEIN p.
- Weicht die Marktlinie stark von der Modelllinie ab (Richtwert ab 3 Punkten Marge oder Total), gilt das als Warnsignal und löst eine gezielte Prüfung von Personal und Daten aus. Es ist kein automatischer Ausschluss und kein Beleg für p.

## 3. Unsicherer Spielerstatus
- Ein fraglicher Spieler blockiert nicht pauschal. Es werden Einsatz- und Ausfallszenario bewertet. Trägt die Untergrenze in beiden Szenarien den Filter, ist eine Farbe möglich, mit Risikoherabstufung nach v1.11.

## 4. Unverändert
65-%-Filter, EV-Schwellen und Farben, keine Wettabgabe, keine Garantien, keine Verlustjagd, keine Zusatzkosten, betting_release=false und money_betting_released=false, Push-/Ganzzahl-Sperre des Rechners, keine Hochstufung auf Nutzerwunsch.

## 5. Hinweis
Diese Regeln erhöhen die Zahl prüfbarer Wetten, nicht deren Erfolgswahrscheinlichkeit. Die bisherige Auswertung zeigt ein zu optimistisches Modell im Bereich 60 bis 80 Prozent. Keine Gewinn- oder Erfolgsgarantie.

## 6. Begriffe und Zwischenstand
- AUSLASSEN: Das p der konkreten Wette liegt unter 65 % oder es gibt keine tragfähige Grundlage, unabhängig vom Preis.
- BEOBACHTEN: Das p liegt bei 65 % oder höher, aber ein Preis oder eine benannte Meldung fehlt noch. Der genaue Preis (Preis für mindestens +3 % EV = 1,03 / p) oder Kipppunkt wird dazugeschrieben.
- Zwischenstand: Kandidaten mit p ab 65 % werden schon vor der letzten Meldung gelistet, mit ihrem offenen Punkt. Fehlende Vollständigkeit der Daten allein verschiebt keine Nennung.
- Das ändert nur die Benennung. Es setzt keine Farbe, senkt keine Schwelle und gibt keine Wette frei. Farben und Freigaben richten sich weiter nach v1.11.
