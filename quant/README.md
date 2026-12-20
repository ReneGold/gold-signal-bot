# Quant Master V1 · Paper-Prototyp

Im Ordner quant mit Python 3.11+ ausführen. Keine Brokerverbindung. Keine automatische Aktivierung.

    python -m pip install numpy pandas
    python -m unittest -v
    python bot.py gold.csv XAUUSD --cost 0.50 > report.json
    python observe.py XAUUSD --cost 0.50

0.50 ist ein frei gewählter Testwert. Komplette Kosten je Hin- und Rückgeschäft einschließlich Spread, Gebühren und Slippage in USD je Unze bzw. BTC angeben. Für Bitcoin BTCUSD und eigene Kosten verwenden. CSV je Markt mit timestamp,open,high,low,close aufsteigend, UTC-Kerzenbeginn, nur abgeschlossene M15-Kerzen. Mindestens 2005 Zeilen, möglichst mehrere Jahre. Keine Prüfung des Symbols bei CSV.

observe.py benötigt TWELVE_DATA_API_KEY in der Umgebung und Zugang zu 5000 M15-Balken. Einmal je Viertelstunde etwa eine Minute nach Schluss aufrufen, ein Prozess pro Markt im selben persistenten Ordner. Optional --telegram mit TELEGRAM_BOT_TOKEN und TELEGRAM_CHAT_ID aus der Umgebung. Keine Schlüssel ins Repository schreiben. Lokales Protokoll und 60 Minuten Sperre nach Signal. Keine automatische Positionsverwaltung. Schlusskurs als Referenz, tatsächliche Verzögerungen und abweichende Kurse separat auswerten.

## Forschungsstand

Kalman-Trend, Momentum und Schwankungsfilter. 200 nächste historische Nachbarn im selben Markt nach euklidischer Distanz. Mindestens 800 abgeschlossene Vergleichsfenster. Geschätzter Nettoertrag mindestens 0,15 R. Alle Parameter sind Hypothesen. Die Trefferhäufigkeit ist unkalibriert, Vergleichsfenster überlappen. Keine Aussage über künftige Gewinne.

Walk-forward ab Index 2000, Einstieg nächste Eröffnung, 1 R = 1,5 ATR(14), Ziel 2 R, Zeitende nach vier Kerzen. Bei Doppelberührung zuerst Verlust, Stop-Gaps zum schlechteren Eröffnungskurs. Lücken setzen Indikatoren zurück. Auswertungen schließen Signale mit Lücken im Folgefenster aus und zählen sie separat. Das kann Ergebnisse verzerren. Auch nach frühem Ausstieg bleiben vier Kerzen Abstand zwischen Signalen. Drawdown nur aus geschlossenen Trades in R. Keine Simulation von Kontogröße oder Hebel.

Vor jeder Nutzung Datenquelle und Kosten prüfen, letzte Zeitperiode unangetastet lassen, gegen einfache Trendregel und V5 bei identischen Kosten vergleichen, danach getrennte Vorwärtsbeobachtung. Keine Freigabe für Echtgeld.

## V2 – experimenteller Phasenfilter

    python bot.py gold.csv XAUUSD --cost 0.50 --regime > v2.json

Der optionale Filter verwendet ein Hidden-Markov-Modell mit festen Parametern. Die Änderung des Schlusskurses geteilt durch den vorherigen ATR folgt modellhaft einer Normalverteilung je Zustand. Mittelwerte −0,30, 0 und +0,30, Standardabweichung 0,65. Die Wahrscheinlichkeit für den Verbleib im Zustand beträgt 92 %. Nach Lücken beginnt die Berechnung mit gleicher Gewichtung. Der Filter verlangt mindestens 55 % Modellgewicht für die Handelsrichtung. Dieses Gewicht ist keine Trefferwahrscheinlichkeit. Die Parameter sind untrainierte Annahmen.

Der Beobachter bleibt bei V1. Beide Varianten blockieren Gold bei Samstagsdaten (UTC). Twelve Data weist für XAU/USD 24/7 aus. Die Sperre dient dem vorsichtigen Abgleich mit den späteren Brokerzeiten. Nur der getrennte Workflow quant-check.yml kann einen Vergleich auf Montag bis Freitag durchführen, falls Samstagsdaten vorkommen. Dieser Test prüft die Software. Er bildet weder Feiertage und tägliche Handelspausen noch die tatsächlichen Ausführungskurse ab.

## V3 – PU Prime Standard / MT5 / XAUUSD

    python volatility.py gold.csv

UTC-M15-Daten wie oben. Auswertung nur im angenäherten regulären Zeitfenster 02 bis 23 Uhr Serverzeit. Keine direkte MT5-Verbindung. Standard ohne gesonderte Kommission, tatsächlicher Spread und Slippage unbekannt. Die Kosten in pu_replay.py sind Szenarien je Unze für Öffnen und Schließen zusammen.

V3 prüft ausschließlich Varianzprognosen. Ab Index 2000 werden vollständige, nicht überlappende Stunden mit vier M15-Logrenditen ausgewertet. GARCH(1,1) mit festen Parametern 0,10 und 0,85, Varianzziel aus den ersten 24 Renditen nach jeder Pause. Vergleich mit dem gleitenden Mittel der letzten 24 quadrierten Renditen. QLIKE = ln(Prognose) + realisierte Varianz / Prognose. Kleiner ist besser. Die Stichprobe wurde bereits für frühere Versuche verwendet. Keine unabhängige Bestätigung, keine Änderung an den Signalen.

## V4 – Wahrscheinlichkeit eines Zieltreffers

    python -m pip install xgboost-cpu==3.0.4
    python v4.py gold.csv

V4 vergleicht drei Prognosen getrennt nach Long und Short. Die Modelle werden nach den ersten 2000 gefilterten Kerzen eingefroren. Alle Trainingsausgänge müssen vor dieser Grenze liegen. Trainingsfenster können sich überschneiden. Der spätere Test nutzt nicht überlappende, vollständige Stunden mit dem V1-Trendfilter vor der Kosten- und Erwartungswertprüfung. Das sind hypothetische Gelegenheiten. Die Stichprobe wurde bereits für frühere Modellversuche genutzt.

Ziel ist TP vor SL innerhalb von vier M15-Kerzen ab nächster Eröffnung. 1,5 ATR Risiko, 3 ATR Ziel. Zeitablauf und Stop zählen beide als kein TP, Doppelberührung konservativ als Stop. Richtungsspezifische Grundhäufigkeit und 200 nächste Nachbarn mit eingefrorenem Trainingsbestand dienen als Vergleich. XGBoost nutzt zusätzlich relativen ATR, HMM-Gewichte und GARCH-Schwankung. Der Brier-Score ist der mittlere quadratische Fehler der Wahrscheinlichkeiten, kleiner ist besser. Der Vergleich misst weder Gewinn noch Ausführungskosten oder die tatsächliche Quote eines Brokers. Keine Live-Anbindung.

## V5 – Monte-Carlo-Test für reguläres Gold

    python v5.py gold.csv

Eigenständiges Experiment ohne XGBoost oder Live-Signale. Jede Variante nutzt dieselben V1-Trendkandidaten ohne EV-Filter und mit mindestens vier Stunden Abstand. Nur vollständige Vierstundenfenster innerhalb der angenäherten Sitzung zählen. Trainingspfade enden vor Index 2000. Für jedes Testfenster entstehen 10.000 Pfade durch Ziehen mit Zurücklegen. Der erste Stundenblock kommt aus den 200 ähnlichsten Trainingsfenstern, drei weitere unabhängig aus dem gesamten Trainingspool. Jeder Block wird in Einheiten des historischen Stopabstands ausgedrückt und an den letzten Schluss angefügt. Abhängigkeiten über Stundengrenzen können verloren gehen.

Eintritt nächste Eröffnung, 1 R = 1,5 ATR. Ziele 1 bis 3 R in Schritten von 0,5 R, Fristen 30 bis 240 Minuten. Bei Ablauf zählt der Schluss, bei unklarer Reihenfolge der Stop. Kostenannahme 0,50 USD je Unze insgesamt. Die Ausgabe MC5 enthält Minuten, Ziel in R, mittlere TP-Prognose, Anzahl TP und SL, prognostiziertes und beobachtetes Netto-R je Einstieg, Brier-Fehler der Simulation und der historischen Richtungsquote. Kleinere Fehler sind besser. Die 20 Vergleiche auf wiederverwendeten Daten eignen sich nur zur Hypothesenbildung. Keine Aussage über Live-Ausführung bei PU Prime.

## V6 – 120 Varianten im historischen Vergleich

    python v6.py gold.csv

Die erste 60-Prozent-Teilstichprobe der gefilterten M15-Kerzen bestimmt die Auswahl. Alle Trainingsausgänge liegen strikt vor der Grenze. Die letzten 40 Prozent dienen nur zur Auswertung. Der Workflow fordert bis zu sechs Seiten vor dem 29.10.2026 an. Die Historie liegt zeitlich vor den V5-Experimenten. Das ist kein prospektiver Test. Es gelten weiterhin die Einschränkungen des PU-Zeitfensters, der Datenquelle und der V5-Ausführungsregeln.

Alle drei Ansätze verwenden dieselben V1-Trendeinstiege mit vollständigen vier Stunden und ohne Überlappung. Keine XGBoost- oder Monte-Carlo-Freigabe. Referenz 1,5 ATR / 3 R / 16 Kerzen. Das Raster kombiniert Stopps von 0,75 bis 2,5 ATR mit fünf Zielmultiplikatoren und vier Fristen. Die feste Variante maximiert den mittleren Nettoertrag in R im Training. Die dynamische Variante gewichtet diesen Mittelwert und den Mittelwert der 100 nächsten Trainingsfenster je zur Hälfte. Abstand nach V1, nur zum Signalzeitpunkt verfügbare Merkmale. Keine Nachjustierung im Test. Jeder Einstieg wird ausgewertet, auch bei negativer Prognose.

Kosten im Training 0,50 USD je Unze, im Test zusätzlich 0,25 und 1,00 bei unveränderter Auswahl. Positivquote inklusive Zeitausstiegen. Drawdown aus abgeschlossenen Ergebnissen in R. Der Vergleich enthält keine echte Kontokurve oder Ausführung bei PU Prime.

## V7 – gemeinsamer Filter für die dynamische V6

    python v7.py gold.csv

V6 bestimmt weiterhin Einstiegskandidaten, Richtung, Stop, Ziel und Zeitlimit. Der XGBoost-Regressor schätzt für die jeweils gewählte Variante den Bruttoertrag in R einschließlich Zeitausstieg. Merkmale sind V1-Trend und Momentum, relative Schwankung, gefilterte Zustandsgewichte und die GARCH-Prognose. Anders als V4 wird keine reine TP-Häufigkeit geschätzt. Pro Variante werden nur Trainingsausgänge verwendet.

Der zweite Schätzer zieht 10.000 Pfade nach V5. Der erste Block stammt aus den 100 nächsten V6-Trainingsbeispielen. Die übrigen Stundenblöcke stammen aus dem gesamten Trainingspool. Nur wenn beide Schätzungen die angenommenen Kosten von 0,50 USD je Unze übertreffen, wird ein Kandidat ausgewählt. Die Kostenvarianten ändern die Auswahl nicht.

Jeder Zeitraum wird separat im Verhältnis 60 zu 40 geteilt und neu trainiert. Der frühere Zeitraum ist eine historische Gegenprobe. Die spätere V6-Stichprobe war bereits bekannt. Ausgaben je Gruppe in der Reihenfolge Anzahl, Summe R, maximaler Rückgang R, Anzahl positiver Ergebnisse. Die 5.000 zufälligen Teilmengen gleicher Größe sind ein beschreibender Vergleich ohne Berücksichtigung zeitlicher Abhängigkeiten. Keine unabhängige Live-Validierung. Bei fehlender Auswahl wird kein Zufallsvergleich durchgeführt.

## V8 – Einzelvergleich mit fortlaufend erweitertem Training

    python v8.py gold.csv

Acht Seiten bis 28.10.2026. Vor Januar, April, Juli und September 2026 wird der V7-Ansatz jeweils auf allen verfügbaren früheren Fenstern trainiert. Fenster über Abschnittsgrenzen bleiben außen vor. Keine Auswahl nach Testresultat. Die Daten wurden bereits für frühere Experimente verwendet. Die Zahl der Trainingsbeispiele und die Abstände der Kandidaten unterscheiden sich von den zwei V7-Tests. Deshalb zählt nur die im selben Lauf berechnete V7-Referenz.

Jede Variante filtert separat die gemeinsamen V7-Einstiege. Trend verlangt übereinstimmende Kursrichtung der letzten vier und sechzehn abgeschlossenen M15-Kerzen (rollierend, keine eigenen H1/H4-Brokerkerzen). Entropie unter 0,95 Bit für die Vorzeichen der letzten 16 Änderungen. London und New York jeweils 08 bis vor 17 Uhr lokal mit Überschneidungen. Der Kalender sperrt volle New Yorker Tage mit FOMC-Entscheidung, CPI oder Employment Situation laut https://www.bls.gov/schedule/2026/home.htm und https://www.federalreserve.gov/monetarypolicy/fomccalendars.htm ohne historische Versionierung. Bayes prüft je gewählter V6-Variante eine positive Nettoquote über 50 Prozent mit Beta(2,2)-Prior und allen Trainingsausgängen. Im Test werden nur frühere Kandidaten derselben ausgewählten Variante nach ihrem Ausgang ergänzt, einschließlich ausgelassener Trades. Eine solche Quote berücksichtigt keine Gewinnhöhe.

Q8 total meldet Anzahl, Netto-R, maximalen Rückgang in R und positive Trades bei 0,50 USD Kosten, dann Netto-R bei 0,25 und 1 USD je Unze. Die Auswahl bleibt bei der Kostenprüfung gleich. Ein kleinerer Drawdown bei weniger Trades allein ist kein Nachweis einer besseren Auswahl. Keine automatische Anwendung im Beobachter.

## V9 – Stabilität des Entropiefilters

    python v9.py gold.csv 2026
    python v9.py earlier.csv 2025

Zwei getrennte Stichproben mit je acht Seiten bis 28.10.2026 bzw. 31.07.2025. Die frühere Gegenprobe verwendet ihre eigene Vorgeschichte. Je vier Trainingsläufe mit wachsender Historie, Testbeginn 2026 im Januar, April, Juli und September, 2025 im Januar, März, Mai und Juli. Alle Filter verwenden dieselben V7-Kandidaten bei angenommenen 0,50 USD Kosten je Unze. V8 bezeichnet hier ausschließlich die Entropievariante. Jeder V9-Filter kommt einzeln dazu.

* Hurst schätzt den Skalierungsexponenten aus Standardabweichungen der Logpreisänderungen über 1, 2, 4 und 8 Kerzen. Schwelle über 0,5. Bei nur 24 Renditen ist das ein grober Indikator.
* Auto verlangt positive Autokovarianz mit Verzögerung eins.
* Multi verlangt Entropie unter 0,95 Bit über 8, 16 und 24 M15-Renditen.
* Stable verwirft Fenster mit maximaler absoluter kumulierter Abweichung vom Renditemittel geteilt durch die L2-Norm der zentrierten Renditen ab 1,36. Dieser CUSUM-Grenzwert ist eine Heuristik.

Q9 meldet Anzahl, Netto-R, stärksten Rückgang in R und profitable Abschlüsse. Danach folgt das mittlere 95-Prozent-Intervall aus 10.000 zirkulären Block-Bootstrap-Stichproben zu je zwei aufeinanderfolgenden UTC-Kalenderwochen einschließlich Nullwochen. withoutBest entfernt die beste Woche, deltaV8 zeigt das gepaarte Intervall der Differenz zur V8 und folds die vier Teilergebnisse. Die Simulation zieht Wochen aus den vorhandenen Ergebnissen und trainiert die Modelle dabei nicht neu. Die Intervalle berücksichtigen weder die frühere Modellauswahl noch Mehrfachtests und sind keine Prognosegarantie. Kein Livehandel.

## V10 – Papiertest, keine Verbindung zu MT5 oder Telegram

Im Ordner quant mit TWELVE_DATA_API_KEY in der Umgebung und den Paketen numpy, pandas und xgboost-cpu==3.0.4 starten.

    python -m unittest
    python paper10.py

Ein Aufruf prüft genau einen Zeitpunkt. Nur eine Instanz gleichzeitig verwenden. Ein dauerhafter lokaler Betrieb benötigt einen persistenten Ordner PAPER_HOME (Standard ~/.quant10) und einen Aufruf kurz nach jedem M15-Schluss. Der erste Aufruf erstellt frozen.npz aus sieben Seiten XAU/USD bis spätestens 28.10.2026. Ab dann liest der Prozess diesen Trainingsbestand ohne spätere Aufnahme von Testergebnissen. Das Journal paper.json enthält Prüfungen und die pro Signal betroffenen Varianten V8 und V9 (Multi). Die Vorschau ist nur Text. Die getrennte V1-Option --telegram wird hier nie verwendet. Keine Zugangsdaten ins Journal oder Repository schreiben.

V10 verwendet die bisherigen Entropieschwellen, die V6-Auswahl und die V7-Freigabe. Unterschiede zum historischen Replay sind der feste Trainingsbestand, die Einzelberechnung der Monte-Carlo-Prognose, der betrachtete Ausschnitt der Kursdaten und die Ausführung. Ein Signal wird binnen fünf Minuten geprüft. Frühester Modell-Einstieg ist die darauf folgende volle Viertelstunde. Stop und Ziel werden am dann beobachteten Eröffnungskurs verankert. Auflösung anhand geschlossener Kerzen. Unklare Doppelberührung zählt als Stop, fehlende Kerzen als GAP ohne Ertrag. Nach einem Kandidaten bleiben vier Stunden ab Modellstart gesperrt. Kein Nachholen verpasster Signale. Keine Feiertagsprüfung, kein Tick-Replay.

Modellkosten pro Unze sind 0,35 USD Spread plus zweimal 0,075 USD Slippage, jeweils multipliziert mit dem Verhältnis der mittleren Handelsspanne über vier Kerzen zum ATR(14), begrenzt auf 0,5 bis 2. Die Kosten werden nachträglich abgezogen und ändern keine Berührungsreihenfolge. Der historische Vergleich v10.compare(df) trennt 60 Prozent Training von 40 Prozent Test. Er verwendet wie V9 die nächste Eröffnung und prüft feste, variable und doppelte variable Kosten. Zahlenfolge je Strategie und Szenario ist Anzahl, Netto-R, Drawdown in R und profitable Abschlüsse. Ein einmaliger Actions-Test auf einem temporären Runner belegt keinen Dauerbetrieb und hinterlässt dort keinen persistenten Trainingsbestand.
