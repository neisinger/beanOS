# Changelog

## 4.0.3 - 2026-12-09

- Fix: Hauptscreen zeigt "ANDERE" aus allen sonstigen Tagesgetränken korrekt an, auch nach Neustart.
- Persistenz: `current_counts.txt` speichert jetzt Espresso, Cappuccino, Batterie-Counter und alle Sonstige-Zähler.
- Migration: Ältere `current_counts.txt`-Formate werden einmalig aus dem Tageslog ergänzt.
- Performance: Wartungswarnungen verwenden zuerst den Cache, bevor Konfiguration/Status erneut geladen werden.
- UI: Statistiktext `Seit: dd.mm.yyyy` auf der Statistikseite etwa 15px nach links verschoben.

## 4.0.2 - 2026-12-09

- Den Ridge-Backtest bei kleinen Datenmengen dynamisch aufteilen.
- Ab 27 durchgehend erfassten Tagen eine Modellschätzung und mindestens drei Vergleichstage ermöglichen.
- Die aktuelle Modellschätzung auch als Schattenmodell anzeigen, wenn die Basisschätzung noch besser ist.
- Schattenmodelle unter 42 Beispielen auf der Vergleichsseite als experimentell kennzeichnen.

## 4.0.1 - 2026-12-09

- Ridge-Vorhersagen ab 14 nutzbaren Beispielen ermöglichen.
- Modelle mit weniger als 42 Beispielen als experimentell kennzeichnen.
- Für aktive experimentelle Modelle die Signalstufe auf Level 1 begrenzen.
- Frühe Modell- und Basisschätzungen auf der Vergleichsseite gegenüberstellen.
