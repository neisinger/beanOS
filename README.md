# beanOS // FIELD MANUAL

> `CONSUMPTION OS 02.7` · `BADGER2040` · `LOCAL NODE`
>
> Kaffee tracking. Wartungssignale. Musteranalyse. Direkt auf dem 1-Bit E-Ink Grid.

![beanOS Hauptbildschirm](images/main_screen.svg)

[![License](https://img.shields.io/badge/LICENSE-GPLv3-blue.svg)](LICENSE)
[![Runtime](https://img.shields.io/badge/RUNTIME-MICROPYTHON-green.svg)](https://micropython.org/)
[![Hardware](https://img.shields.io/badge/HARDWARE-BADGER2040-orange.svg)](https://shop.pimoroni.com/products/badger-2040)

---

## `01 // SYSTEMSTATE`

beanOS ist ein lokales Kaffee-Tracking-System für den Pimoroni Badger2040. Betrieb, Datenanalyse und Benutzeroberfläche laufen auf dem Gerät. Keine Cloud. Kein Account. Keine Telemetrie.

**Aktive Module**

```text
ESPRESSO  █ Espresso- und Cappuccino-Zähler
GETRAENKE █ Sechs zusätzliche Getränketypen
STATISTIK █ 7 Tage / 30 Tage / Gesamt
WOCHENTAG █ Durchschnittliche Tagesmuster
BOHNEN    █ Packung, Verbrauch und Restdauer
ACHIEVE   █ Meilensteine und Streaks
WARTUNG   █ Zeit- und nutzungsbasierte Signale
BATTERY   █ VSYS/VREF-Messung und USB-Erkennung
beanAI    █ Lokales Mehrmodell für die Folgevorsage
```

**Display:** 296 × 128 Pixel, 1-Bit E-Ink

**Eingabe:** A / B / C / UP / DOWN

**Speicher:** lokale CSV-, JSON- und Textdateien

---

## `02 // SCHNELLPFAD`

- [Installation](#03--installation)
- [Gerät starten](#04--gerat-starten)
- [Bedienung](#05--bedienung)
- [Statistiken](#06--statistiknetz)
- [beanAI](#07--beanai-prediction-core)
- [Datenbank](#08--lokale-datenbank)
- [Assets](#09--bild-und-signalarchiv)
- [Architektur](#10--systemarchitektur)
- [Entwicklung](#11--entwicklerterminal)
- [Fehleranalyse](#12--fehleranalyse)

---

## `03 // INSTALLATION`

### Pflichtpaket

Übertrage diese Dateien in dasselbe Root-Verzeichnis des Badger2040:

```text
main.py
bean_app.mpy
ui_bitmaps.py
icon_bitmaps.py
```

`bean_app.py` ist die Quellversion. Auf dem Gerät wird vorzugsweise `bean_app.mpy` ausgeführt.

### Optionales Bildarchiv

```text
images/bootscreen_296x128.bin
images/main_296x128.bin
images/sleep_296x128.bin
images/achievement_296x128.bin
images/bean_pack_296x128.bin
images/maintenance_296x128.bin
```

Die Anwendung sucht zusätzlich Legacy-Pfade unter `images/pixelart/`.

### Bootprobe

Eine gültige Bitmap hat die folgenden Signale:

```text
Auflösung: 296 × 128
Zeilenbreite: 37 Bytes
Gesamtgröße: 4736 Bytes
Format: 1-Bit, MSB-first
```

Falls kein Bild gefunden wird, zeigt `main.py` einen Text-Fallback.

---

## `04 // GERÄT STARTEN`

```text
POWER ON
  │
  ├─ main.py initialisiert Badger2040
  ├─ Bootsplash wird zeilenweise gelesen
  ├─ GC sammelt Speicher vor dem App-Laden
  └─ bean_app.mpy übernimmt die Laufzeit
```

Beim Import werden große Bitmap-Puffer vermieden. UI und Icondaten werden nur bei Bedarf geladen.

### Neustart

Nach einem Update Geräte-Neustart ausführen. Lokale Nutzerdaten dürfen dabei erhalten bleiben:

```text
kaffee_log.csv
current_date.txt
current_counts.txt
achievements.json
maintenance_status.json
```

---

## `05 // BEDIENUNG`

### Hauptbildschirm

| Taste | Funktion |
|---|---|
| `A` | Espresso +1 |
| `B` | Cappuccino +1 |
| `C` | Zusatzgetränke-Menü |
| `UP` | Hauptmenü öffnen |
| `DOWN` | Aktuelles Datum um einen Tag erhöhen |

### Hauptmenü

| Taste | Funktion |
|---|---|
| `UP / DOWN` | Auswahl bewegen |
| `A` | Eintrag öffnen |
| `C` | Menü verlassen |

**Menünodes:**

```text
00  BOHNEN
01  STATISTIKEN
02  TAGESZÄHLER RESET
03  DATUM ÄNDERN
04  WARTUNGSHISTORIE
05  ACHIEVEMENTS
06  INFORMATION
```

### Untermenüs

UP/DOWN bewegt Optionen. A bestätigt. C verlässt den Untermodus.

---

## `06 // STATISTIKNETZ`

Die Statistikansicht besitzt sechs Nodes:

| Page | Modul |
|---|---|
| `00` | Getränke |
| `01` | Wochentage |
| `02` | Bohnen |
| `03` | beanAI Status |
| `04` | beanAI Vorhersage |
| `05` | beanAI Datenbasis |

UP/DOWN scrollt durch alle sechs Seiten.

Auf Seite 0 und 1:

- `A` wechselt zum vorherigen Zeitfenster
- `B` wechselt zum nächsten Zeitfenster
- `C` verlässt Statistik

```text
7 Tage <-> Gesamt <-> 30 Tage
```

### Getränke

- Durchschnittliche Getränke pro Tag
- Tage ohne Kaffee
- Espresso-Gesamtwert
- Cappuccino-Gesamtwert
- Aktuelles Zeitfenster

### Wochentage

Balkendiagramm über Montag bis Sonntag.

Für belastbare Aussagen benötigt die Wochentagsansicht mindestens 28 erfasste Tage. Bei weniger Daten erscheint ein Fortschrittshinweis.

### Bohnen

Die Bohnenansicht berechnet aus historischen Tagesdaten und Packungsstarts:

- geschätzter Jahresverbrauch
- geschätzte Gramm pro Getränk
- geschätzte Dauer einer Packung
- Datum der aktuellen Packung
- geschätzte verbleibende Tage

Eine einzelne neue Packung liefert noch keine vollständige Verbrauchshistorie. Die Anzeige kennzeichnet solche Werte als Prognose.

---

## `07 // beanAI PREDICTION CORE`

beanAI ist ein lokales Mehrmodell. Es sendet keine Daten aus und benötigt keine Cloud.

### Lernsignale

```text
lag 1  // vorheriger Tag
lag 2  // zweiter Vorgängertag
lag 7  // gleiche Woche
lag 14 // doppelte Woche
roll 7 // 7-Tage-Trendschnitt
next   // morgiger Wochentag
```

Das Modell kombiniert:

1. Ähnlichkeit historischer Kontextsequenzen
2. Gelernte Übergänge wie viel → wenig
3. Aktualitätsgewichtung
4. Kurzfristigen Trend
5. Wochentagskontext

Die Ausgabe ist immer eine ganze Kaffeemenge. Der Wert wird nicht aus einem Dezimaldurchschnitt gerundet.

### Drei Ausgabeseiten

**STATUS**

- Profilstärke
- erfasste Tage
- erfasste Wochentage
- Level 1–5

**VORHERSAGE**

- morgiges Datum
- Wochentag
- vorhergesagte ganze Kaffeemenge
- Sicherheitswert

**DATENBASIS**

- erfasste Tage
- Tage mit Kaffee
- Tage ohne Kaffee
- abgedeckte Wochentage von 7

Bei wenig Daten ist die Vorhersage niedrig bewertet oder wird als noch nicht belastbar angezeigt.

---

## `08 // LOKALE DATENBANK`

| Datei | Inhalt |
|---|---|
| `kaffee_log.csv` | Tageszähler, Wartungseinträge, Packungsstarts |
| `current_date.txt` | aktuelles Gerätedatum |
| `current_counts.txt` | laufende Tageszähler |
| `achievements.json` | freigeschaltete Achievements |
| `maintenance_status.json` | letzte Wartungen und Getränkegrenzen |

### Schreibschutz

`safe_write_file()` schreibt zuerst in eine temporäre Datei und bewegt bestehende Daten in ein `.bak`-Backup. Dadurch werden Schreibabbrüche begrenzt.

Bei einem Update:

- Nur Programmdateien und Assets überschreiben
- Nutzerdateien behalten
- Vor einem Geräte-Reset lokal sichern

---

## `09 // BILD- UND SIGNALARCHIV`

### Boot

```text
images/bootscreen_296x128.bin
```

### Hauptbildschirm

```text
images/pixelart/Badger Screen main.png
images/main_296x128.bin
```

### Benachrichtigungen

```text
images/achievement_296x128.bin
images/bean_pack_296x128.bin
images/maintenance_296x128.bin
```

### Ruhemodus

```text
images/sleep_296x128.bin
```

Alle Gerätenscreens werden als 296 × 128 gerendert. `.bin`-Dateien werden zeilenweise gelesen, nicht als große Speicherblöcke importiert.

### Screen Archive

<table>
<tr>
<td width="33%"><img src="images/main_screen.svg" alt="Hauptbildschirm"/></td>
<td width="33%"><img src="images/main_menu.svg" alt="Hauptmenü"/></td>
<td width="33%"><img src="images/drink_menu.svg" alt="Getränkemenü"/></td>
</tr>
<tr>
<td width="33%"><img src="images/statistics_view.svg" alt="Getränke"/></td>
<td width="33%"><img src="images/weekday_statistics.svg" alt="Wochentage"/></td>
<td width="33%"><img src="images/bean_statistics_view.svg" alt="Bohnen"/></td>
</tr>
<tr>
<td width="33%"><img src="images/beanai_status.svg" alt="beanAI Status"/></td>
<td width="33%"><img src="images/beanai_prediction.svg" alt="beanAI Vorhersage"/></td>
<td width="33%"><img src="images/beanai_data.svg" alt="beanAI Datenbasis"/></td>
</tr>
</table>

Weitere Renders:

- `achievement_notification.svg`
- `maintenance_warning.svg`
- `bean_pack_notification.svg`
- `achievements_menu.svg`
- `maintenance_menu.svg`
- `bean_pack_menu.svg`

---

## `10 // SYSTEMARCHITEKTUR`

```text
main.py
  │
  ├─ Boot-Frame
  ├─ GC / Speicherinitialisierung
  └─ Import bean_app.mpy

bean_app.mpy
  │
  ├─ Hardware / Buttons
  ├─ Datenparser und Caches
  ├─ Statistikmodell
  ├─ beanAI-Vorhersage
  ├─ Wartungslogik
  └─ Achievement-System

Lazy Assets
  │
  ├─ ui_bitmaps.py
  └─ icon_bitmaps.py
```

### MPY erzeugen

```bash
mpy-cross -O2 -o bean_app.mpy bean_app.py
```

### Syntax prüfen

```bash
python3 -m py_compile main.py bean_app.py tools/render_screens.py
```

### Renders erzeugen

```bash
python3 tools/render_screens.py
```

Der Render-Generator verwendet echte PNG-/BIN-Hintergrundassets und legt darüber die aktuellen Text- und UI-Ebenen.

---

## `11 // ENTWICKLERTERMINAL`

### Hauptmodule

| Datei | Aufgabe |
|---|---|
| `main.py` | minimalistischer Bootstrap |
| `bean_app.py` | vollständige Anwendung |
| `bean_app.mpy` | vorkompiliertes Gerätetarget |
| `ui_bitmaps.py` | Bitmap-Pfadverwaltung |
| `icon_bitmaps.py` | Achievement-Icons |
| `tools/render_screens.py` | README-Screengenerator |

### Neue Statistikseite

1. Seitennummer in der Navigation ergänzen.
2. Titel in `draw_statistics_view()` hinzufügen.
3. Datenblock für die Seite implementieren.
4. UP/DOWN-Grenzen prüfen.
5. C-Abbruch erhalten.
6. Render aktualisieren.

### Speicherregeln

- Keine großen Bildpuffer beim Modulimport
- `.bin` zeilenweise laden
- Daten nur bei Cache-Invalidierung neu einlesen
- `gc.collect()` nach großen Berechnungen
- UI nur bei Zustandsänderung neu zeichnen

---

## `12 // FEHLERANALYSE`

### Weißer oder leerer Bootscreen

- Ist `images/bootscreen_296x128.bin` vorhanden?
- Ist die Datei 4736 Bytes groß?
- Sind 37 Bytes pro Zeile vorhanden?
- Wird MSB-first verwendet?

### MemoryError beim Laden

- Ist `bean_app.mpy` vorhanden?
- Wird vor dem Import GC ausgeführt?
- Werden unnötige große Python-Puffer importiert?
- Ist das Gerät auf eine ältere Firmware rückgerundet?

### Statistik knallt ab

- Prüfe die Seitennummerierung auf modulo 6.
- Prüfe Fensterwerte auf `7`, `30` oder `0`.
- Prüfe CSV-Zeilen auf gültige Ganzzahlen.
- Prüfe fehlende oder beschädigte Datumseinträge.

### Bildschirm friert ein

- Notification kann eine Eingabe zuerst abfangen.
- Wartungswarnungen können einen Refresh vorziehen.
- Der Sleep-Timer pausiert in Statistik- und Achievement-Ansichten.

---

## `13 // DATENSICHERUNG`

Vor Firmwarewechsel oder Geräte-Reset:

```text
kaffee_log.csv
current_date.txt
current_counts.txt
achievements.json
maintenance_status.json
```

Diese Dateien sind Nutzerdaten und dürfen bei einem Codeupdate nicht aus Repository-Beispielen ersetzt werden.

---

## `14 // LIZENZ & AUTHOR`

beanOS steht unter der **GNU GPL v3**. Der vollständige Lizenztext liegt in [LICENSE](LICENSE).

Entwickelt von **Joao Neisinger**.

```text
TRACK THE COFFEE
LEARN THE SIGNAL
MAINTAIN THE MACHINE
```
