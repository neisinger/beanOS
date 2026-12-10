# Changelog

## 5.0.0 - 2026-12-10

- Major-Release für den vollständigen Nap-/Learning-Workflow.
- beanAI lernt höchstens einmal pro Datum im ersten Nap.
- Learning-Ergebnisse werden in `learning_result.json` persistent gecacht.
- Jeder Lernlauf wird in `brain_log.csv` protokolliert.
- Eigenes Learning-Overlay mit Top-Leiste und drei Kästchenrahmen; Center zeigt `beanAI lernt gerade`.
- BEAN-Morse-Signal läuft ausschließlich während des aktiven Learning-Screens.
- Nap-Countdown kann per beliebiger Taste abgebrochen werden.
- Sleep-Timer wird nach dem Wakeup zurückgesetzt.
- Heutige Zähler werden beim Start aus der Tageslogzeile statt aus veralteten Counter-State-Dateien wiederhergestellt.
- Debug-Ausgaben werden bei `debug_enabled=true` zusätzlich in `beanos_debug.log` gespeichert.
- Release-Artefakte auf `.mpy` aktualisiert.

## 4.1.3 - 2026-12-10

- Nap-Reihenfolge korrigiert: vor dem Schlafen jetzt `Main -> Learning (falls nötig) -> Nap-Screen`.
- Learning-Overlay verbessert: obere Leiste wird zuverlässig gezeichnet und der Text `beanAI lernt gerade` sitzt im mittleren (Cappuccino-)Kästchen.
- `bean_app.mpy` für die neue Screen-Logik neu kompiliert.

## 4.1.2 - 2026-12-10

- Release-Artefakte auf `.mpy` aktualisiert und neu kompiliert:
  - `bean_app.mpy`
  - `ui_bitmaps.mpy`
  - `icon_bitmaps.mpy`
- Deployment-Hinweis für Gerätebetrieb mit kompilierten Modulen: `main.py` als Start-Loader beibehalten, Kernmodule als `.mpy` verwenden.

## 4.1.1 - 2026-12-10

- Runtime-Flags in `maintenance_config.json` erweitert:
  - `debug_enabled` zum Ein-/Ausschalten serieller Debug-Ausgaben
  - `sleep_timeout_seconds` zur Konfiguration des Sleep/Nap-Timeouts (Ganzzahl, mindestens 5)
- Laufzeit-Initialisierung aktualisiert: `DEBUG` und `SLEEP_TIMEOUT_SECONDS` werden bei jedem Config-Reload auf Defaults zurückgesetzt und dann aus der Konfiguration übernommen.
- Dokumentation für Runtime-Flags in der README ergänzt.

## 4.1.0 - 2026-12-10

- beanAI-Lernen läuft höchstens einmal pro Datum: erster Nap rechnet, weitere Naps nutzen `learning_result.json`.
- Neuer Tagescache `learning_result.json` für Prognose/MAE/Methode/Status; bei `Tag zurücksetzen` und bestätigtem `Datum ändern` wird der Cache invalidiert.
- Neuer Trainingsverlauf `brain_log.csv` mit Trimming auf die letzten 120 Zeilen bei großen Dateien.
- Nap-Ablauf erweitert: eigener Learning-Screen vor dem Rechnen, danach Wiederherstellung des Sleep-Screens vor `display.halt()`.
- Sleep-Screen-Rendering in `draw_sleep_screen()` ausgelagert; Learning-Bitmap-Suche und Fallbacks ergänzt.
- Neue Assets für Learning-Screen integriert (`images/pixelart/Badger Screens learning.png`, `images/pixelart/learning_296x128.bin`) und `ui_bitmaps.py` um `get_learning_bitmap_file()` erweitert.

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
