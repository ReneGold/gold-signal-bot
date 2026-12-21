# AURUM V1 · eigenständiger Papierindikator

[Quelltext zum Kopieren](AURUM_V1.pine)

Im zweiten TradingView-Konto einen neuen Indikator im Pine Editor anlegen. Den gesamten Vorlagentext durch den Quelltext ab der ersten Zeile ersetzen, speichern und zum Chart hinzufügen. Startvorschlag XAUUSD, normale Kerzen, 15 Minuten. Der Indikator verwendet den gewählten Minutenchart, ohne Verbindung zu QUANT MASTER oder einem Broker.

## Anzeige

- Türkis und Gold zeigen EMA 20 und EMA 50. Steigender EMA 50 gegenüber drei Kerzen zuvor und EMA 20 darüber ergeben Aufwärtstrend. Für Abwärtstrend spiegeln. Sonst neutral.
- Der ADX (14/14) misst die Trendstärke. Standardmäßig liegt die Mindestschwelle bei 20, ab 30 steht „stark“. Die Richtung wird zusätzlich mit +DI und −DI geprüft.
- Unten verläuft der RSI 14 mit Marken bei 30, 50 und 70. Er bewegt sich live. Das Dashboard zeigt Trend, ADX und RSI der letzten geschlossenen Kerze.
- Grün und Rot zeigen die aktuellen Zonen am Tief bzw. Hoch der vorherigen 20 Kerzen. Breite 0,4 × ATR der vorigen Kerze, begrenzt auf 25 % der Spanne. Die Boxen bewegen sich mit dem Zeitfenster.
- Blau und Violett zeigen pro Richtung die jüngste bestätigte Drei-Kerzen-Lücke. Beim bullischen FVG liegt das aktuelle Tief über dem Hoch vor zwei Kerzen. Beim bärischen FVG gilt das Gegenteil. Mindestgröße 0,1 ATR. Keine Lücken über Handelspausen. Eine neue Lücke ersetzt die alte derselben Richtung. Vollständig gefüllte Lücken entfallen beim Schluss der Kerze, spätestens nach 40 Folgekerzen. Die Anzeige lässt sich abschalten, die Berechnung bleibt aktiv.

## Signale bei Kerzenschluss

BUY braucht Aufwärtstrend, ADX mindestens 20, +DI über −DI, steigenden RSI zwischen 50 und 70 sowie eine grüne Kerze. Zusätzlich muss das Tief die obere Kaufzonengrenze erreichen oder unterschreiten und der Schluss darüber liegen. Alternativ genügt ein Rücklauf in ein bestehendes bullisches FVG mit Schluss darüber, ohne es vollständig zu füllen. SELL spiegelt die Bedingungen mit fallendem RSI zwischen 30 und 50.

Der Schlusskurs ist der simulierte Einstieg. Der Stop-Abstand ist der größere Wert aus 1,5 ATR und dem Abstand zum Signalextrem plus 0,2 ATR, auf volle Ticks aufgerundet. Ziel standardmäßig das Doppelte. Keine nachträgliche Verschiebung. Grün und Rot ab Einstieg zeigen Gewinn- und Risikobereich. Historische Markierungen bleiben bis zum Zeichnungslimit erhalten.

Jeweils ein simulierter Trade. Auswertung ab der nächsten Kerze, maximal 16 Folgekerzen. Bei gleichzeitiger Berührung zuerst SL, außer die Kerze eröffnet bereits am oder jenseits des Ziels. Schlechtere Stop-Eröffnung wird berücksichtigt. Statuswechsel und Ausstiegsalarm erst bei Kerzenschluss. Keine Kosten, Slippage oder Lotberechnung. Keine Renditeprüfung.

Optional im zweiten Konto Alarm für AURUM V1 und alle alert()-Funktionsaufrufe anlegen. Einstiegsmeldungen enthalten Symbol, Zeitrahmen, Richtung und die drei Preise. Ausstiegsmeldungen enthalten Grund und Modellkurs. Kein Webhook erforderlich. Kein automatischer Handel.
