<div align="center">

```text
██████╗ ███████╗ █████╗ ███╗   ██╗ ██████╗ ███████╗
██╔══██╗██╔════╝██╔══██╗████╗  ██║██╔═══██╗██╔════╝
██████╔╝█████╗  ███████║██╔██╗ ██║██║   ██║███████╗
██╔══██╗██╔══╝  ██╔══██║██║╚██╗██║██║   ██║╚════██║
██████╔╝███████╗██║  ██║██║ ╚████║╚██████╔╝███████║
╚═════╝ ╚══════╝╚═╝  ╚═╝╚═╝  ╚═══╝ ╚═════╝ ╚══════╝

        CONSUMPTION OS // BADGER2040 // NODE 04.1.2
```

**Lokales Kaffee-Tracking. Wartungssignale. Mustererkennung.**

[![License](https://img.shields.io/badge/LICENSE-GPLv3-00A3FF.svg)](LICENSE)
[![MicroPython](https://img.shields.io/badge/RUNTIME-MICROPYTHON-00C853.svg)](https://micropython.org/)
[![Hardware](https://img.shields.io/badge/HARDWARE-BADGER2040-FF6D00.svg)](https://shop.pimoroni.com/products/badger-2040)
[![Display](https://img.shields.io/badge/DISPLAY-296×128_1--BIT-111111.svg)](#-hardware)

![beanOS Hauptbildschirm](images/main_screen.svg)

</div>

---

## ◈ NETWORK IDENT

`beanOS` ist ein Offline-Betriebssystem für Kaffeeverbrauch auf dem Pimoroni Badger2040. Alle Daten bleiben auf dem Gerät. Keine Cloud. Kein Account. Keine Live-Telemetrie.

```text
┌─────────────────────────────── SYSTEM STATE ───────────────────────────────┐
│ HARDWARE   BADGER2040 / RP2040 / 296×128 E-Ink                            │
│ RUNTIME    MicroPython                                                       │
│ CORE       Espresso · Cappuccino · Zusatzgetränke · Wartung · Achievements │
│ INTEL      Lokales beanAI Mehrmodell / 84-Tage-Kontext                     │
│ STORAGE    CSV / JSON / Text                                                │
│ NETWORK    NONE                                                             │
└────────────────────────────────────────────────────────────────────────────┘
```

---

## ◈ TABLE OF CONTENTS

```text
[01]  BOOT SEQUENCE       → 00–01
[02]  INSTALLATION        → 02
[03]  BUTTON INTERFACE    → 03
[04]  STATISTICS MATRIX   → 04
[05]  beanAI CORE         → 05
[06]  DATA VAULT          → 06
[07]  SCREEN ARCHIVE      → 07
[08]  SYSTEM ARCHITECTURE → 08
[09]  DEVELOPER TERMINAL  → 09
[10]  FAILURE PROTOCOL    → 10
```

- [Hardware](#-hardware)
- [Installation](#-installation)
- [Bedienung](#-bedienung)
- [Statistiksystem](#-statistiksystem)
- [beanAI](#-beanai)
- [Lokale Dateien](#-lokale-dateien)
- [Screen Archive](#-screen-archive)
- [Systemarchitektur](#-systemarchitektur)
- [Entwicklung](#-entwicklung)
- [Fehlerdiagnose](#-fehlerdiagnose)

---

## ◈ HARDWARE

| NODE | SPEC |
|---|---|
| DISPLAY | Pimoroni Badger2040, 296 × 128, 1-Bit E-Ink |
| RUNTIME | MicroPython |
| INPUT | A / B / C / UP / DOWN |
| BATTERY | VSYS ADC29 + VREF ADC28 |
| USB | GPIO24 USB-Erkennung |
| STORAGE | Lokale Dateiablage |
| NETWORK | Nicht erforderlich |

---

## ◈ INSTALLATION

### 01 // FLASHE DAS PROGRAMM

Übertrage diese Dateien in dasselbe Root-Verzeichnis:

```text
main.py
bean_app.mpy
ui_bitmaps.mpy
icon_bitmaps.mpy
```

`main.py` bleibt als Start-Loader auf dem Gerät. Die Kernmodule laufen vorkompiliert als `.mpy`.

### 02 // MOUNT DAS ARCHIV

```text
images/bootscreen_296x128.bin
images/main_296x128.bin
images/sleep_296x128.bin
images/achievement_296x128.bin
images/bean_pack_296x128.bin
images/maintenance_296x128.bin
```

Die Suchroutine erkennt auch ältere Pfade unter `images/pixelart/`.

### 03 // VALIDATE BOOT IMAGE

```text
DIMENSION     296 × 128
BYTES / ROW   37
TOTAL         4736
FORMAT        1-Bit / MSB-first
```

Wenn keine Bootsplash-Datei gefunden wird, startet `main.py` mit einem Text-Fallback.

---

## ◈ BOOT SEQUENCE

```text
POWER ON
   │
   ├─[A] HARDWARE INITIALIZATION
   │       badger2040 + display + battery pins
   │
   ├─[B] BOOT FRAME
   │       bootscreen_296x128.bin wird zeilenweise geladen
   │
   ├─[C] MEMORY CLEAN
   │       gc.collect() vor App-Import
   │
   └─[D] KERNEL HANDOFF
           import bean_app / bean_app.mpy
```

Die Anwendung importiert Bitmap- und Icon-Daten nur dann, wenn sie gebraucht werden.

---

## ◈ BEDIENUNG

### MAIN SCREEN

| KEY | COMMAND |
|---|---|
| `A` | Espresso +1 |
| `B` | Cappuccino +1 |
| `C` | Zusatzgetränke-Menü |
| `UP` | Hauptmenü öffnen |
| `DOWN` | Datum um einen Tag erhöhen |

### MENU ROUTING

| KEY | COMMAND |
|---|---|
| `UP / DOWN` | Auswahl bewegen |
| `A` | Node öffnen |
| `C` | Menü verlassen |

```text
00  BOHNEN
01  STATISTIKEN
02  TAGESZÄHLER RESET
03  DATUM ÄNDERN
04  WARTUNGSHISTORIE
05  ACHIEVEMENTS
06  INFORMATION
```

---

## ◈ STATISTIKSYSTEM

Die Statistikansicht besitzt sechs Seiten:

| PAGE | MODULE |
|---|---|
| `00` | Getränke |
| `01` | Wochentage |
| `02` | Bohnen |
| `03` | beanAI Status |
| `04` | beanAI Vorhersage |
| `05` | beanAI Datenbasis |

```text
UP / DOWN  →  PAGE +1 / PAGE -1
A / B      →  ZEITFENSTER auf Seite 00 und 01
C          →  STATISTIK VERLASSEN
```

### Zeitfenster

```text
7 Tage  →  30 Tage  →  Gesamt  →  7 Tage
```

### Getränke

- Durchschnitt pro Tag
- Tage ohne Kaffee
- Espresso und Cappuccino
- gewähltes Zeitfenster

### Wochentage

Vergleicht Montag bis Sonntag als Balkenprofil. Für belastbare 30-Tage-Muster werden mindestens vier Wochen Daten empfohlen.

### Bohnen

Berechnet:

- geschätzten Jahresverbrauch
- Gramm pro Getränk
- durchschnittliche Packungsdauer
- aktives Packungsdatum
- geschätzte verbleibende Resttage

Neue oder unvollständige Packungen werden als offene Prognose gekennzeichnet.

---

## ◈ beanAI

> `LOCAL PREDICTION CORE v4.1.2 / NO CLOUD / NO TELEMETRY / LEARN & PERSIST`

beanAI ist ein lokal lernendes Mehrmodell auf dem Badger2040. Es trainiert Ridge-Regression direkt auf dem Gerät und speichert Gewichte persistent in `brain.json`.

### Lernmodelle (v4.1.2)

#### Stage 1: Base Forecast
Basis-Vorhersage mittels Wochentagsmuster (7-Tage-Profil):
- Durchschnitt pro Wochentag
- Fallback wenn noch nicht genug Daten
- Gewichte: Espresso 8g, Cappuccino 16g, Andere 10g

#### Stage 2: Ridge Regression (v4.1.2)
Automatisches Lernen von Trinkmustern:

| SIGNAL | ERKLÄRUNG |
|---|---|
| `LAG-2` | Getränke vor 2 Tagen |
| `LAG-7` | Getränke vor 7 Tagen |
| `ROLL-7` | 7-Tage-Mittelwert |
| `WEEKDAY` | One-Hot für jeden Wochentag (Mo–So) |
| `BIAS` | Konstanter Offset |

**13 Features total**: 11 Wochentag-/Verlaufssignale plus zwei Jahreszyklus-Signale. Saisonale Gewichte werden erst ab **365 erfassten Tagen** freigegeben.

**Freigabebedingungen (ALLE müssen erfüllt sein):**
1. ≥42 Trainingsbeispiele gesammelt
2. ≥14 Tage mit überlappenden Vorhersagedaten
3. Basis-Vorhersage funktioniert (MAE > 0)
4. Modell mindestens 10% besser als Basis (model_mae ≤ 0.90 × base_mae)
5. Zweiter Ridge-Lauf erfolgreich

Sobald alle Bedingungen erfüllt sind:
- Der Status wechselt auf der Vorhersageseite zu "**Modell**"
- Gewichte werden in `brain.json` gespeichert
- Beim nächsten beanAI/Prognose-Aufruf werden Gewichte geladen

### Lernen im Nap (ab v4.1.2)

- Das teure Backtesting läuft höchstens **einmal pro Kalendertag** im ersten Nap.
- Das Ergebnis wird in `learning_result.json` gespeichert und von beanAI/Bohnenansichten wiederverwendet.
- Jeder Lernlauf wird in `brain_log.csv` protokolliert (für einen separaten Trainings-Screen).
- `brain.json` bleibt klein und enthält nur die aktuell freigegebenen Gewichte.

**Status-Anzeige auf der Vorhersageseite:**
```text
Modell                        (wenn Ridge freigegeben)
Modell: 23/42 Beispiele      (wie viele bis Freigabe)
Einfache Schätzung           (Standard für neue Geräte)
Zu wenig Daten               (weder Ridge noch Basis verfügbar)
```

#### Stage 3: Packungsdauer-Prognose (v4.1.2)
Vorhersage der Bohnenpackungs-Restdauer mit automatischer Kalibrierung:

- **k-Faktor**: Median der letzten 3–5 gültigen Packungen (0,5–2,0 begrenzt)
- **Forecast**: Morgen = Stage 2 Vorhersage, später = 7-Tage-Profil (letzte 28 Tage)
- **Horizont**: max. 120 Tage
- **Backtest**: 50% und 75% Packungsdauer mit damaligen Daten
- **Kalibrierungsstatus**: "Lokal kalibriert" nur mit ≥3 Packungen UND ≥10% MAE-Verbesserung

### Brain Persistence (v4.1.2)

Trainierte Gewichte werden persistent gespeichert:

| EIGENSCHAFT | WERT |
|---|---|
| **Datei** | `brain.json` (Geräte-Root) |
| **Format** | JSON mit 6-stelliger Dezimalgenauigkeit |
| **Speicherung** | Automatisch bei Ridge-Freigabe |
| **Laden** | Beim nächsten Lern-/Status-Aufruf, wenn Gewichte benötigt werden |
| **Invalidierung** | Durch expliziten Brain-Reset oder neues freigegebenes Training |

**Beispiel brain.json:**
```json
{
  "weights": [0.123456, 1.234567, -0.234567, ...],
  "training_count": 48,
  "timestamp": "1000",
  "feature_count": 11
}
```

Die Gewichte bleiben über Neustarts erhalten und beeinflussen Vorhersagen ab der nächsten Berechnung.

### Vorhersageausgabe (v4.1.2)

**Seite 1–2: Getränke & Bohnen**
- Verbrauch (heute + abgeschlossene Tage)
- Packungsdauer-Prognose
- Restdauer und Leerdatum
- Kalibrierungsstatus

**Seite 3: Status**
- Lernfortschritt
- Freigabebedingungen (falls noch nicht erfüllt)
- Speicherverbrauch

**beanAI-Seite 3: Vorhersage**
- Morgige Vorhersage (Getränke)
- Modellstatus
- Vergleich Base vs. Ridge (MAE + Testtage)

```text
MORGEN: 08.12.2026 DI
PROGNOSE: 2 KAFFEES
MODELL: Ridge (23/42)
MAE: 1,2 Tage (18 Vergleichstage)
```

### Datenbasis (v4.1.2)

Konkrete Metriken statt abstrakter Level:

```text
Trainingsbeispiele: 23/42
Modellstatus: Einfache Schätzung → Modell
Packungen: 2 (Kalibrierung offen)
Brain: brain.json vorhanden, 48 Beispiele
```

---

## ◈ LOKALE DATEIEN

| FILE | SIGNAL |
|---|---|
| `kaffee_log.csv` | Tageswerte, Wartungen, Packungsstarts |
| `current_date.txt` | aktuelles Gerätedatum |
| `current_counts.txt` | laufende Tageszähler |
| `achievements.json` | freigeschaltete Achievements |
| `maintenance_status.json` | Wartungsstände und Grenzen |
| `maintenance_config.json` | optionale PC-Konfiguration (z. B. Nap-Screen an/aus) |
| `brain.json` | **[v3.0+]** Trainierte Ridge-Regressionsgewichte inkl. Saison-Signalen |
| `learning_result.json` | Tagesergebnis von beanAI (`learned_for` + Ergebnis-Tupel) |
| `brain_log.csv` | Verlauf der Lernläufe (`Datum,n,base_mae,model_mae,released,weights`) |

### Laufzeit-Flags per maintenance_config.json steuern

In `maintenance_config.json` können folgende Top-Level-Felder (zusätzlich zu `tasks`) gesetzt werden:

```json
{
  "nap_screen_enabled": true,
  "debug_enabled": false,
  "sleep_timeout_seconds": 20
}
```

- `true` = Nap-Screen wird angezeigt
- `false` = Nap-Screen wird beim Sleep übersprungen
- `debug_enabled` = serielle Debug-Ausgaben ein/aus
- `sleep_timeout_seconds` = Inaktivitätszeit bis Nap (Ganzzahl, mindestens 5)

Hinweis: Der beanAI-Lernscreen (`beanAI lernt ...` oder Learning-Bitmap) wird beim ersten Nap des Tages trotzdem kurz gezeigt, falls ein Tages-Lernlauf nötig ist.

### Brain.json (v4.1.2)

Die `brain.json` Datei speichert trainierte Machine-Learning-Gewichte persistent:

```json
{
  "weights": [0.123, 1.234, -0.345, ...],
  "training_count": 48,
  "timestamp": "1000",
  "feature_count": 11
}
```

**Automatisches Verhalten:**
- **Speichern**: Wenn Ridge-Modell freigegeben wird (alle 5 Bedingungen erfüllt)
- **Laden**: Beim nächsten beanAI-/Prognose-Aufruf, wenn vorhanden
- **Aktualisieren**: Erfolgreiches neues Training überschreibt gespeicherte Gewichte
- **Brain löschen**: Nur manuell oder über einen späteren Reset-Mechanismus

Gewichte bleiben über Neustarts erhalten und beeinflussen Vorhersagen sofort.

### Schreibroutine

`safe_write_file()` verwendet temporäre Dateien und `.bak`-Backups, bevor bestehende Inhalte ersetzt werden.

**Bei Updates:**

```text
KEEP  kaffee_log.csv
KEEP  current_date.txt
KEEP  current_counts.txt
KEEP  achievements.json
KEEP  maintenance_status.json
KEEP  brain.json
```

Nur Programmdateien und Assets überschreiben.

---

## ◈ SCREEN ARCHIVE

<table>
<tr>
<td width="33%"><img src="images/main_screen.svg" alt="Hauptbildschirm"/></td>
<td width="33%"><img src="images/main_menu.svg" alt="Hauptmenü"/></td>
<td width="33%"><img src="images/drink_menu.svg" alt="Getränkemenü"/></td>
</tr>
<tr>
<td align="center">MAIN</td>
<td align="center">MENU</td>
<td align="center">DRINKS</td>
</tr>
<tr>
<td width="33%"><img src="images/statistics_view.svg" alt="Getränke"/></td>
<td width="33%"><img src="images/weekday_statistics.svg" alt="Wochentage"/></td>
<td width="33%"><img src="images/bean_statistics_view.svg" alt="Bohnen"/></td>
</tr>
<tr>
<td align="center">DRINKS</td>
<td align="center">WEEK</td>
<td align="center">BEANS</td>
</tr>
<tr>
<td width="33%"><img src="images/beanai_status.svg" alt="beanAI Status"/></td>
<td width="33%"><img src="images/beanai_prediction.svg" alt="beanAI Vorhersage"/></td>
<td width="33%"><img src="images/beanai_data.svg" alt="beanAI Datenbasis"/></td>
</tr>
<tr>
<td align="center">STATUS</td>
<td align="center">PREDICT</td>
<td align="center">DATA</td>
</tr>
</table>

Weitere Frames:

```text
achievement_notification.svg
maintenance_warning.svg
bean_pack_notification.svg
achievements_menu.svg
maintenance_menu.svg
bean_pack_menu.svg
```

Die Renders werden aus echten PNG-/BIN-Assets erzeugt:

```bash
python3 tools/render_screens.py
```

---

## ◈ SYSTEMARCHITEKTUR

```text
                      ┌────────────────┐
                      │    main.py     │
                      │ BOOT / GC / UI │
                      └───────┬────────┘
                              │
                              ▼
                      ┌────────────────┐
                      │  bean_app.mpy  │
                      │ APPLICATION    │
                      └───────┬────────┘
                              │ lazy load
              ┌───────────────┼───────────────┐
              ▼               ▼               ▼
       ui_bitmaps.py    icon_bitmaps.py    badger_os
              │               │               │
              └───────────────┴───────────────┘
                              │
                              ▼
                 CSV / JSON / DATA CACHE
```

Der Bootstrap bleibt klein. Die Anwendung wird als vorkompiliertes MicroPython-Modul geladen.

### MPY-Kernel erzeugen

```bash
mpy-cross -O2 -o bean_app.mpy bean_app.py
mpy-cross -O2 -o ui_bitmaps.mpy ui_bitmaps.py
mpy-cross -O2 -o icon_bitmaps.mpy icon_bitmaps.py
```

### Syntax prüfen

```bash
python3 -m py_compile main.py bean_app.py tools/render_screens.py
```

---

## ◈ ENTWICKLUNG

| FILE | MODULE |
|---|---|
| `main.py` | Bootloader und Bootsplash |
| `bean_app.py` | vollständige Anwendung |
| `bean_app.mpy` | vorkompiliertes Gerätetarget |
| `ui_bitmaps.py` | Bitmap-Pfadverwaltung |
| `ui_bitmaps.mpy` | vorkompiliertes Bitmap-Modul |
| `icon_bitmaps.py` | Achievement-Icons |
| `icon_bitmaps.mpy` | vorkompiliertes Icon-Modul |
| `tools/render_screens.py` | README-Screengenerator |

### Neue Statistikseite

1. Seitennummer festlegen.
2. Titel in `draw_statistics_view()` ergänzen.
3. Datenblock implementieren.
4. UP/DOWN modulo korrekt setzen.
5. C-Abbruch erhalten.
6. Render-SVG neu generieren.

### Speicherprotokoll

```text
NO  große Bitmap-Puffer beim Import
NO  vollständiges CSV in eine Liste laden
YES zeilenweise .bin-Streams
YES gc.collect() nach großen Berechnungen
YES UI-Caches nur bei Datenänderung invalidieren
```

---

## ◈ FEHLERDIAGNOSE

### BOOT SIGNAL LOST

- liegt `images/bootscreen_296x128.bin` vor?
- ist die Datei 4736 Bytes groß?
- sind 37 Bytes pro Zeile vorhanden?
- wird MSB-first verwendet?

### MEMORY OVERFLOW

- ist `bean_app.mpy` vorhanden?
- läuft `gc.collect()` vor dem Import?
- werden unnötige Bitmap-Puffer geladen?
- sind Cache-Dateien gültig und nicht korrupt?

### STATISTICS CRASH

- Seitennummer mit modulo 6 prüfen.
- Zeitfenster nur `7`, `30` oder `0`.
- CSV-Datumswerte gültig prüfen.
- beschädigte oder nicht parsbare Logzeilen prüfen.

### DISPLAY NOT REFRESHING

- wurde `update_display()` aufgerufen?
- blockiert eine Notification den Bildschirm?
- ist eine Wartungswarnung aktiv?
- pausiert der Sleep-Timer wegen Statistikansicht?

---

## ◈ DATENSICHERUNG

Vor Firmware- oder Gerätewechsel sichern:

```text
kaffee_log.csv
current_date.txt
current_counts.txt
achievements.json
maintenance_status.json
```

Nutzerdaten sind Gerätedaten. Sie dürfen bei einem Codeupdate nicht durch Repository-Beispielwerte ersetzt werden.

---

## ◈ LICENSE

beanOS steht unter der **GNU GPL v3**.

```text
LICENSE: GNU GENERAL PUBLIC LICENSE VERSION 3
AUTHOR:  Joao Neisinger
```

---

<div align="center">

```text
TRACK THE COFFEE
LEARN THE SIGNAL
MAINTAIN THE MACHINE
```

**END OF FIELD MANUAL // beanOS NODE 04.1.2**

</div>
