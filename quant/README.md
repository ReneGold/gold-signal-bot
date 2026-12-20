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
