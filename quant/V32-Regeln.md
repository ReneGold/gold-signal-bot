# V32 · Gold M5 · Regeln für die Simulation

Stand 21.12.2026. Nur Papierhandel. Primärziel vor Auswertung auf 2 Stop-Abstände festgelegt. 1,5 / 2,5 / 3 dienen dem Vergleich. Keine automatische Auswahl. Unberührter Vorwärtstest ab 2027 vorgesehen, kein Zeitplan aktiviert.

## Einstieg

Mo–Fr, 07:00 einschließlich bis 21:00 ausschließlich, Europe/Berlin, Zeit des Kerzenschlusses. Standardkerzen XAU/USD in UTC. Die vorigen 36 M5-Kerzen müssen lückenlos vorliegen. L und H sind deren tiefstes Tief und höchstes Hoch. V ist der einfache Mittelwert der letzten 14 True Ranges inklusive Signalkerze. True Range = max(Hoch, voriger Schluss) − min(Tief, voriger Schluss).

* BUY wenn Tief < L, Schluss > L und Schluss > Eröffnung.
* SELL wenn Hoch > H, Schluss < H und Schluss < Eröffnung.
* Nur ab 60 Punkten. Einstieg zur nächsten M5-Eröffnung. D = 1,5 × V, auf zwei Nachkommastellen gerundet. Kostenannahme für Ein- und Ausstieg zusammen 0,50 USD je Unze, höchstens 15 % von D. Keine echte Spreadmessung.
* Nach einem Einstieg bleiben die zwölf folgenden M5-Kerzen für neue Signale gesperrt. Höchstens zwei Einstiege pro Berliner Tag. Fehlen Daten im Auswertungsfenster, bleibt der Platz belegt und das Ergebnis entfällt.

## Punkte, maximal 100

Für SELL Richtungen spiegeln. H1 und M15 sind zuletzt abgeschlossene UTC-Kerzen. Filterdetails stehen in v30.trend und v18.states.

| Kriterium für BUY | Punkte |
|---|---:|
| M15 Kalman-Steigung positiv | 10 |
| H1 Kalman-Steigung positiv und positives Regime im Markov-Modell | 10 |
| Gültiger Fehlausbruch | 10 |
| Tief mindestens 0,2 V unter L | 10 |
| Schluss über allen drei vorherigen Hochs | 15 |
| Schluss in den oberen 30 % der Kerze | 15 |
| RSI 14 steigend zwischen 50 und 70 inklusive, bei SELL fallend 30 bis 50 | 10 |
| V geteilt durch Median der letzten 96 V zwischen 0,65 und 1,8 inklusive | 10 |
| 08:00 bis vor 17:00 Berlin | 5 |
| 1,5 V vor Rundung mindestens 5 USD | 5 |

C ab 60, B ab 70, A ab 80, A+ ab 90. Keine Wahrscheinlichkeiten. Bayes separat je Jahr und Richtung ab 20 früheren Ergebnissen, maximal 80, nach v18.accept. Nur Vergleich, kein Pflichtfilter.

## Ausstieg und Risiko

BUY Stop = Einstieg − D, Ziel = Einstieg + 2D. SELL umgekehrt. Keine Teilverkäufe oder Stopverschiebung. Spätestens Schluss der 12. Kerze ab Einstieg. Bei Eröffnung jenseits des Ziels zählt das Ziel, bei schlechterem Stopkurs der Eröffnungskurs. Bei unklarer Reihenfolge innerhalb der Kerze zählt der Stop zuerst.

Budget pro Trade = 0,0025 × aktuelles Eigenkapital. Ein-Lot-Verlust bis Stop in Kontowährung inklusive Kosten bestimmen. Volumen auf zulässige Stufe abrunden, Maximum beachten. Unter Mindestvolumen auslassen. Keine Verdopplung. Kurslücken können das geplante Risiko überschreiten.

Die historische Auswertung arbeitet mit kontinuierlichen Einheiten. 1 R = D + 0,50 USD je Unze. Stress mit denselben Einstiegen und 1 USD Kosten bei unverändertem Nenner. Keine echte Broker-Lotstufe, Margin oder Währungsumrechnung in der Renditesimulation. Die Funktion lots ist separat getestet.
