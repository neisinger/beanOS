# beanAI - Technische Dokumentation

> **Lokales Lernsystem für Kaffeeverbrauch**
> Ridge-Regression + Persistent Storage auf Badger2040

---

## Inhalt

1. [Überblick](#überblick)
2. [Ridge-Regression Modell](#ridge-regression-modell)
3. [Wie oft wird trainiert?](#wie-oft-wird-trainiert)
4. [Wann läuft beanAI?](#wann-läuft-beanai)
5. [Freigabebedingungen](#freigabebedingungen)
6. [Brain Persistence](#brain-persistence)
7. [Status-Logik](#status-logik)
8. [Debug-Output](#debug-output)
9. [Praktische Beispiele](#praktische-beispiele)

---

## Überblick

Das **beanAI Brain System** trainiert ein Ridge-Regressions-Modell direkt auf dem Badger2040 und speichert trainierte Gewichte persistent in `brain.json`.

### Drei Vorhersage-Methoden (Hierarchie)

```
┌─────────────────────────────────────────────────────┐
│ 1. RIDGE-MODELL (wenn trainiert & freigegeben)     │
│    - Beste Genauigkeit bei genug Daten             │
│    - Status: "Modell"                              │
└─────────────────────────────────────────────────────┘
                        ↓
┌─────────────────────────────────────────────────────┐
│ 2. BASIS-VORHERSAGE (Wochentags-Profil)            │
│    - Fallback wenn Ridge nicht verfügbar           │
│    - Status: "Einfache Schätzung"                  │
└─────────────────────────────────────────────────────┘
                        ↓
┌─────────────────────────────────────────────────────┐
│ 3. KEINE VORHERSAGE (zu wenig Daten)               │
│    - Status: "Zu wenig Daten"                      │
└─────────────────────────────────────────────────────┘
```

### Anzeigen auf der Vergleichsseite

| Anzeige | Bedeutung |
|---|---|
| **MAE** | Mean Absolute Error: durchschnittliche Abweichung der zurückgerechneten Vorhersagen in Kaffees pro Tag. Je kleiner, desto genauer. |
| **MAE B** | MAE der einfachen Basis-Schätzung. |
| **MAE M** | MAE des Ridge-Modells. |
| **n=** | Anzahl der abgeschlossenen Tage mit nutzbaren Getränkedaten. |
| **BT=** | Anzahl der Tage im Backtest, für die sowohl Basis als auch Modell eine Vorhersage liefern konnten. |
| **AKTIV** | Die Vorhersage wird aktuell für den nächsten Tag verwendet. |
| **SCHATTEN** | Das Modell wird berechnet und sichtbar verglichen, bleibt aber hinter der besseren Basis-Schätzung. |
| **EXP.** | Das Modell ist mit weniger als 42 Trainingsbeispielen noch experimentell. |

Beispiel: `MAE 1,4` bedeutet, dass die Vorhersage im Backtest durchschnittlich
um 1,4 Kaffees pro Tag vom tatsächlichen Wert abwich. Bei `BT=5` beruht dieser
Vergleich auf fünf gemeinsamen Testtagen.

---

## Ridge-Regression Modell

### Die 13 Features

Ridge-Regression mit **13 Input-Features** trainiert automatische Muster:

| # | Feature | Erklärung | Beispiel |
|---|---------|-----------|---------|
| 0 | **Bias** | Konstanter Offset | 0.42 |
| 1-7 | **Weekday (One-Hot)** | 7 binäre Wochentags-Features | Mo=1, Di=0, ... |
| 8 | **LAG-2** | Drinks vor 2 Tagen | 3 Espressos |
| 9 | **LAG-7** | Drinks vor 7 Tagen (gleicher Wochentag) | 4 Cappuccinos |
| 10 | **ROLL-7** | 7-Tage-Mittelwert | 3.2 Drinks/Tag |
| 11 | **SEASON-SIN** | Sinus des Jahreszyklus | Jahreszeit-Signal |
| 12 | **SEASON-COS** | Kosinus des Jahreszyklus | Jahreszeit-Signal |

### One-Hot Encoding für Wochentage

Für jeden Tag wird genau ein Wochentag-Bit gesetzt:

```
Montag:    [0, 1, 0, 0, 0, 0, 0]
Dienstag:  [0, 0, 1, 0, 0, 0, 0]
Mittwoch:  [0, 0, 0, 1, 0, 0, 0]
Donnerstag:[0, 0, 0, 0, 1, 0, 0]
Freitag:   [0, 0, 0, 0, 0, 1, 0]
Samstag:   [0, 0, 0, 0, 0, 0, 1]
Sonntag:   [1, 0, 0, 0, 0, 0, 0]
```

### Ridge-Gleichung

```
prediction = w₀ + w₁*weekday₁ + w₂*weekday₂ + ... 
             + w₈*lag2 + w₉*lag7 + w₁₀*roll7

Beispiel:
  Dienstag, lag2=3, lag7=4, roll7=3.2
  = 0.5 + 0.2*0 + 0.3*1 + 0.1*0 + 0.4*0 + 0.6*0 + 0.1*0 + 0.1*0
    + 0.2*3 + 0.1*4 + 0.3*3.2
  = 0.5 + 0.3 + 0.6 + 0.4 + 0.96
  = 2.76
  → Gerundet: 3 Drinks (Montag)
```

### Training: Cholesky-Zerlegung

Ridge-Regression löst: `(X^T X + λI) w = X^T y`

beanOS verwendet **Cholesky-Zerlegung** für Stabilität:

```python
def ridge_solve(values, target_ord):
    # 1. Sammle Feature-Matrix X und Target-Vektor y
    # 2. Berechne Gram-Matrix: G = X^T X + λI
    # 3. Cholesky-Zerlegung: L L^T = G
    # 4. Solve L z = X^T y (Forward Substitution)
    # 5. Solve L^T w = z (Backward Substitution)
    # 6. Return w = Gewichte
```

**Parameter:**
- `λ (Lambda)` = `1.0` in [`bean_app.py`](bean_app.py) (Regularisierung zur Vermeidung von Overfitting)
- Mindestens **42 Trainingsbeispiele** erforderlich

---

## Wie oft wird trainiert?

Es gibt keinen festen Lern-Timer oder Hintergrundprozess. `ridge_solve()` läuft synchron, wenn `get_learning_status()` aufgerufen wird.

Beim ersten Aufruf werden zwei Ridge-Rechenschritte geprüft:

1. **Testtraining:** `ridge_solve(values, test_start - 2)` erstellt Gewichte für einen Backtest der letzten 28 Tage.
2. **Volltraining:** Nur wenn die Freigabebedingungen erfüllt sind, wird `ridge_solve(values, target_ord - 1)` erneut mit allen verfügbaren Daten bis gestern ausgeführt.

Dadurch kann beanAI bei jedem Neuzeichnen einer betroffenen Ansicht rechnen:

- Beim Öffnen der beanAI-Seite
- Beim Zeichnen der Statistik-/Packungsansicht
- Nach Eingriffen, die eine Ansicht neu aufbauen

Sind die Freigabebedingungen erfüllt, werden neue Gewichte sofort in `brain.json` gespeichert. Beim nächsten Aufruf werden sie dadurch erneut trainiert und überschrieben, sobald die Bedingungen weiterhin erfüllt sind. Es gibt keinen täglichen eigenen Trainingszeitpunkt und keinen inkrementellen Gewichtsupdate-Schritt.

Die Basis-Vorhersage hat keinen separaten Trainingslauf. Sie wird bei Bedarf aus den vorhandenen Wochentagwerten berechnet.

## Wann läuft beanAI?

„Läuft“ bedeutet hier nicht dauerhaft im Hintergrund:

- Die Geräte-Initialisierung lädt vorhandene Gewichte nur indirekt, sobald `get_learning_status()` wieder aufgerufen wird.
- Ohne mindestens 42 gültige Trainingsbeispiele zeigt die Oberfläche die Basis-Vorhersage oder „Zu wenig Daten“.
- Sind Daten und Backtest gültig, aber Ridge mindestens $10\%$ schlechter als oder nicht besser als die Basis, bleibt das Modell gesperrt.
- Sind alle fünf Freigabebedingungen erfüllt, wird `method = "Modell"`, die Gewichte werden gespeichert und morgige Werte werden mit Ridge berechnet.
- Sind bereits Gewichte gespeichert, aber die aktuellen Bedingungen gerade nicht erfüllt, werden die alten Gewichte geladen und für eine Ridge-Vorhersage verwendet. Die Logik kennzeichnet das Modell dann aber weiterhin als verfügbares Modell.

Aktiv heißt bei beanAI also: gespeicherte Gewichte oder ein erfolgreich freigegebenes, lokales Modell stehen für eine Prognose zur Verfügung. Das Gerät lernt nicht kontinuierlich im Sekundentakt.

---

## Freigabebedingungen

Damit Ridge-Modell **aktiviert** wird, müssen **ALLE 5 Bedingungen** erfüllt sein:

### 1. Genug Trainingsbeispiele: `test_training_count ≥ 42`

```
test_training_count = Anzahl der letzten 42 Tage mit mindestens 1 Getränk

Beispiel:
  - Letzter Tag: 2 Getränke ✓
  - Vorgestern: 1 Getränk ✓
  - 3 Tage zurück: 0 Getränke (Lücke, nicht gezählt)
  - ...
  - Nach 42 Tagen mit Daten: Bedingung 1 erfüllt ✓
```

### 2. Genug Überlappung: `ridge_common_count ≥ 14`

```
ridge_common_count = Tage wo BEIDE Vorhersagen möglich sind

Grund: Ridge braucht mindestens 7 vorige Tage (LAG-7)
  - Ridge kann nur vorhersagen ab Tag 8+
  - Basis kann ab Tag 1 vorhersagen
  - Gemeinsame Tage: mindestens 14 für verlässlichen Vergleich

Beispiel:
  Tag 1-7: Nur Basis verfügbar (zu wenig History)
  Tag 8+: Ridge + Basis beide verfügbar
  Vergleich der letzten 42 Tage: 42-7 = 35 Tage, aber 14 reichen
```

### 3. Basis funktioniert: `base_mae > 0`

```
base_mae = Mean Absolute Error der Basis-Vorhersage

Mindestens: base_mae > 0 (nicht Null, nicht NaN)

Beispiel Backtest (letzte 42 Tage):
  Tag 8:  Prognose=3, Actual=2  → Error=1
  Tag 9:  Prognose=2, Actual=3  → Error=1
  Tag 10: Prognose=4, Actual=3  → Error=1
  ...
  Durchschnitt = (1+1+1+...) / count = MAE

Wenn base_mae = 0 → Prognose war perfekt oder keine Daten
```

### 4. Ridge besser als Basis: `model_mae ≤ 0.90 * base_mae`

```
model_mae = Mean Absolute Error von Ridge-Vorhersage
base_mae = Mean Absolute Error von Basis-Vorhersage

Bedingung: Ridge muss mindestens 10% besser sein

Beispiel:
  base_mae = 1.5 Drinks
  Schwelle = 0.90 * 1.5 = 1.35 Drinks
  model_mae = 1.2 Drinks
  
  1.2 ≤ 1.35 ✓ Ridge ist besser, Bedingung erfüllt
```

### 5. Stabiles Training: `full_training_count ≥ 42`

```
full_training_count = Ridge-Modell trainiert mit ≥42 Beispielen

Nach Freigabebedingungen 1-4 erfüllt:
  - Trainiere Ridge neu mit ALLEN verfügbaren Daten
  - Prüfe dass ≥42 Trainings-Beispiele vorhanden sind
  - Wenn ja: Modell ist stabil, Freigabe bestätigt

Warum zweiter Lauf?
  - Erster Lauf: Testet mit Training/Test-Split
  - Zweiter Lauf: Trainiert mit allen Daten für beste Vorhersage
```

### Freigabe-Entscheidungsbaum

```
┌─ test_training_count ≥ 42 ?
│  │
│  ├─ NEIN → Status: "Modell: 5/42 Beispiele" (zeige Fortschritt)
│  │
│  └─ JA ──→ ┌─ ridge_common_count ≥ 14 ?
│            │
│            ├─ NEIN → Status: "Modell: 42/42 Beispiele, 7/14 Testtage"
│            │
│            └─ JA ──→ ┌─ base_mae > 0 ?
│                      │
│                      ├─ NEIN → Status: "Zu wenig Daten"
│                      │
│                      └─ JA ──→ ┌─ model_mae ≤ 0.90 * base_mae ?
│                                │
│                                ├─ NEIN → Status: "Modell nicht besser als Basis"
│                                │        (MAE: Basis 1.5, Modell 1.6)
│                                │
│                                └─ JA ──→ ┌─ full_training_count ≥ 42 ?
│                                          │
│                                          ├─ NEIN → Status: "Zu wenig Daten"
│                                          │
│                                          └─ JA ──→ ✓✓✓ MODELL FREIGEGEBEN
│                                                    Status: "Modell"
│                                                    brain.json wird gespeichert
```

---

## Brain Persistence

### brain.json Struktur

```json
{
  "weights": [
    0.123456,  // w₀: Bias
    0.234567,  // w₁: Montag
    -0.345678, // w₂: Dienstag
    0.456789,  // w₃: Mittwoch
    0.567890,  // w₄: Donnerstag
    0.678901,  // w₅: Freitag
    0.789012,  // w₆: Samstag
    -0.890123, // w₇: Sonntag
    0.901234,  // w₈: LAG-2
    0.123456,  // w₉: LAG-7
    0.234567   // w₁₀: ROLL-7
  ],
  "training_count": 48,
  "timestamp": "1000",
  "feature_count": 11
}
```

### Speicherung

```python
def save_brain_weights(weights, training_count, timestamp):
    """
    Automatisch aufgerufen wenn:
    - Alle 5 Freigabebedingungen erfüllt sind
    - Ridge-Modell stabil trainiert wurde
    
    Speichert in: /brain.json
    Format: JSON mit 6-stelliger Dezimalgenauigkeit
    """
    brain_data = {
        "weights": [round(w, 6) for w in weights],
        "training_count": training_count,
        "timestamp": str(timestamp),
        "feature_count": 11
    }
    with open("brain.json", "w") as f:
        json.dump(brain_data, f)
```

### Laden

```python
def load_brain_weights():
    """
    Wird aufgerufen, wenn beanAI den Modellstatus oder eine Vorhersage neu berechnet
    
    Wenn brain.json vorhanden:
      - Lade Gewichte
      - Validiere Feature-Count (muss 11 sein)
      - Verwende für Vorhersagen
    
    Wenn brain.json fehlt oder invalid:
      - Fallback zu Basis-Vorhersage
      - Starte Ridge-Training neu
    """
    if not file_exists("brain.json"):
        return None, None, None
    
    try:
        with open("brain.json", "r") as f:
            brain_data = json.load(f)
        
        weights = brain_data.get("weights")
        if weights and len(weights) == 11:
            return weights, brain_data["training_count"], brain_data["timestamp"]
    except:
        pass
    
    return None, None, None
```

### Aktualisierung

Neue Daten lösen kein eigenes Training aus. Beim nächsten beanAI-/Prognose-Aufruf werden die aktuellen Daten neu ausgewertet:

- Ein erfolgreicher neuer Lauf überschreibt `brain.json`.
- Ein nicht erfolgreicher Lauf kann vorhandene Gewichte weiter verwenden.
- Es gibt derzeit keine automatische Brain-Invalidierung bei jeder Log- oder Datumsänderung.
- Benutzer können eine bestehende `brain.json` manuell löschen, um das Modell neu aufzubauen.

---

## Status-Logik

### In `get_learning_status()`

```python
def get_learning_status(cache):
    """
    Bestimmt aktuellen Modell-Status basierend auf Daten
    """
    
    # 1. Sammle Trainings-Daten
    values = load_drink_history(cache)
    tracking_days = cache["tracking_days"]
    
    # 2. Berechne test_training_count
    test_data = get_training_data_until_yesterday(values, tracking_days)
    test_training_count = len([d for d in test_data if d > 0])
    
    # 3. Berechne Basis-Vorhersage + MAE
    base_mae = calculate_base_mae(values)
    
    # 4. Teste Ridge auf einem zeitlich sauberen Backtest
    if test_training_count >= 42:
        # Test training bis vor der 28-Tage-Testphase
        ridge_weights, model_mae = ridge_train_and_test(test_data)
        ridge_common_count = count_overlapping_days()
        
        # 5. Prüfe alle 5 Freigabebedingungen
        if (test_training_count >= 42 and 
            ridge_common_count >= 14 and 
            base_mae > 0 and 
            model_mae <= 0.90 * base_mae):
            
            # 6. Trainiere nochmal mit ganzen Daten
            full_weights, full_training_count = ridge_solve(values)
            
            if full_training_count >= 42:
                # ✓ MODELL FREIGEGEBEN
                save_brain_weights(full_weights, full_training_count, today_ord)
                method = "Modell"
                model_released = True
            else:
                method = "Einfache Schätzung"
                unmet_condition = "Zu wenig Daten für zweites Training"
        else:
            # Prüfe welche Bedingung fehlt
            if test_training_count < 42:
                unmet_condition = "Modell: " + str(test_training_count) + "/42 Beispiele"
            elif ridge_common_count < 14:
                unmet_condition = "Modell: " + str(ridge_common_count) + "/14 Testtage"
            elif base_mae <= 0:
                unmet_condition = "Zu wenig Daten"
            else:  # model_mae > threshold
                mae_base = round(base_mae, 2)
                mae_model = round(model_mae, 2)
                unmet_condition = f"Modell nicht besser als Basis (B:{mae_base} vs M:{mae_model})"
            
            method = "Einfache Schätzung"
    else:
        # Zu wenig Daten
        method = "Einfache Schätzung"
        unmet_condition = "Modell: " + str(test_training_count) + "/42 Beispiele"
    
    # 7. Wenn keine neuen Gewichte freigegeben wurden, gespeicherte Gewichte laden
    if not model_released:
        saved_weights, saved_count, _ = load_brain_weights()
        if saved_weights:
            full_weights = saved_weights
            full_training_count = saved_count
            model_available = True
            prediction = ridge_prediction(full_weights, tomorrow, values, base_prediction)
            method = "Modell"
    
    return {
        "method": method,
        "unmet_condition": unmet_condition,
        "weights": full_weights,
        "prediction": prediction,
        "base_mae": base_mae,
        "model_mae": model_mae,
        "test_training_count": test_training_count,
        "ridge_common_count": ridge_common_count
    }
```

---

## Debug-Output

Mit `DEBUG = True` in bean_app.py wird auf der seriellen Konsole folgende Ausgabe gezeigt:

### Beim Modell-Training

```
DEBUG: get_learning_status()
DEBUG: test_training_count = 48 (↑≥42)
DEBUG: ridge_common_count = 23 (↑≥14)
DEBUG: base_mae = 1.23, model_mae = 1.05 (↑✓ 1.05 ≤ 0.90×1.23)
DEBUG: full_training_count = 48 (↑≥42)
DEBUG: ALL CONDITIONS MET - MODEL RELEASED
DEBUG: Ridge weights:
       w0=0.42 (bias)
       w1-w7=-0.1 to 0.3 (weekdays)
       w8=0.2 (lag2)
       w9=0.15 (lag7)
       w10=0.25 (roll7)
DEBUG: Brain weights saved: 48 examples
```

### Beim Backtest gegen Brain

```
DEBUG: Base forecast test days: 35
DEBUG: Base MAE: 1.23 days (35 test days)
DEBUG: Ridge MAE: 1.05 days (35 common test days)
DEBUG: Ridge improvement: 14.6% better than base
DEBUG: Brain loaded: 48 examples from timestamp 1000
```

### Wenn Bedingung fehlt

```
DEBUG: test_training_count = 23 / 42 (UNMET)
DEBUG: Status: "Einfache Schätzung"
DEBUG: Next milestone: 19 more days to unlock model
```

---

## Praktische Beispiele

### Beispiel 1: Neues Gerät - erste 7 Tage

```
Tag 1: 1 Espresso
       Status: "Zu wenig Daten"
       Grund: 1/42 Beispiele, keine LAG-7 möglich

Tag 7: 5 Espressos (je 1/Tag)
       Status: "Zu wenig Daten"
       Grund: 7/42 Beispiele, LAG-7 jetzt möglich aber zu wenig History

Tag 8: 1 Cappuccino
       test_training_count = 8
       ridge_common_count = 1 (erste gemeinsame Vorhersage)
       Status: "Einfache Schätzung"
       Grund: 8/42 Beispiele
```

### Beispiel 2: Nach 42 Tagen mit Daten

```
Tag 50: 42 Tage mit ≥1 Getränk
        base_mae = 1.3 Drinks
        model_mae = 1.15 Drinks (1.15 ≤ 0.90×1.3 = 1.17 ✓)
        ridge_common_count = 42 Tage
        full_training_count = 50 Tage
        
        ✓✓✓ ALLE 5 BEDINGUNGEN ERFÜLLT
        
        Status: "Modell"
        Brain wird gespeichert in brain.json
        Morgen: Ridge-Vorhersage verwenden
```

### Beispiel 3: Vorhersage mit Ridge

```
Trainierte Gewichte (von brain.json):
  w0=0.5  (bias)
  w1-w7: [0.2, 0.3, 0.1, 0.4, 0.6, 0.1, 0.1] (Montag-Sonntag)
  w8=0.15 (lag2)
  w9=0.2  (lag7)
  w10=0.3 (roll7)

Morgen = Freitag, Vergangenheit:
  Vortag (Donnerstag):   3 Drinks
  2 Tage zurück (Mittwoch): 2 Drinks
  7 Tage zurück (Freitag): 4 Drinks
  Roll-7: 2.9 Drinks/Tag

Features:
  [1, 0, 0, 0, 0, 1, 0, 0, 2, 4, 2.9]
  
Vorhersage:
  = 0.5 + 0*0.2 + 0*0.3 + 0*0.1 + 0*0.4 + 1*0.6 + 0*0.1 + 0*0.1
    + 2*0.15 + 4*0.2 + 2.9*0.3
  = 0.5 + 0.6 + 0.3 + 0.8 + 0.87
  = 3.07
  
  Gerundet: 3 Drinks (Freitag)
```

### Beispiel 4: Brain über Reboot

```
VOR NEUSTART:
  - brain.json vorhanden mit 48 Beispielen
  - Ridge-Modell trainiert und freigegeben
  - beanAI-Vorhersageseite zeigt "Modell"

NEUSTART:
  - Beim nächsten Status-/Vorhersage-Aufruf werden Gewichte geladen
  - 11 Gewichte stehen für die Vorhersage bereit
  - Kein sofortiger Neutraining-Lauf beim Boot
  - Status bleibt "Modell", solange das gespeicherte Modell verwendet wird

NACH NEUEN GETRÄNKEDATEN:
  - Neuer Tag oder neue Getränke ändern den Datenbestand
  - Beim nächsten Aufruf wird Ridge mit aktuellen Daten neu bewertet
  - Bei erfüllten Bedingungen werden aktualisierte Gewichte gespeichert
```

---

## LED als KI-Anzeige

Die LED auf GPIO 25 zeigt an, dass die beanAI-Konsole aktiv ist:

- Leuchtend, solange eine der drei beanAI-Seiten offen ist
- Aus in allen anderen Ansichten, bei Start und in der Wartezeit

Die LED ist damit keine Berechnungsanzeige für einzelne Millisekunden. Sie zeigt „KI läuft/interaktiv genutzt“. Die eigentliche Ridge-Berechnung kann dabei synchron beim Öffnen oder Wechseln einer Seite ausgeführt werden.

---

## Zusammenfassung: Von Daten zu Vorhersage

```
TIMELINE:

Tag 1-7:   Log sammelt Daten → Zu wenig Daten
Day 8+:    Ridge kann trainieren → Einfache Schätzung (Basis)
Day 42+:   Genug Trainingsbeispiele → Prüfe Bedingungen
Day 50:    Modell besser als Basis → ✓ MODELL FREIGEGEBEN
           brain.json gespeichert, beanAI-Vorhersageseite zeigt "Modell"
Day 51+:   Ridge-Vorhersagen für morgen
Neuaufruf: brain.json wird bei Bedarf geladen, Ridge steht wieder zur Verfügung
           Keine Verzögerung, vollständig persistent

---

DATENFLUSS:

Getränk-Log (kaffee_log.csv)
      ↓
load_drink_history() → Feature-Extraktion
      ↓
ridge_solve() → Cholesky-Zerlegung → Gewichte w
      ↓
Prüfe 5 Freigabebedingungen
      ↓
      ├─ NEIN → Status: "Einfache Schätzung"
      │
      └─ JA → save_brain_weights(w) → brain.json
             Status: "Modell"
                ↓
            ridge_prediction(w) → Vorhersage morgen
                ↓
            beanAI-Vorhersageseite anzeigen
                ↓
            Neuer Aufruf → load_brain_weights() → w
                ↓
            Vorhersage bleibt verfügbar
```

---

## Technical Reference

### In bean_app.py

| Funktion | Zeile | Zweck |
|----------|-------|-------|
| `ridge_solve()` | 1968 | Trainiere Ridge mit Cholesky |
| `ridge_prediction()` | 2023 | Vorhersage mit Gewichten |
| `save_brain_weights()` | 2039 | Speichere in brain.json |
| `load_brain_weights()` | 2067 | Lade von brain.json |
| `get_learning_status()` | 2097 | Prüfe Freigabebedingungen |
| `base_drink_prediction()` | 1911 | Basis-Vorhersage (7-Tage) |

### Konstanten

```python
RIDGE_FEATURE_COUNT = 11      # Anzahl Features
RIDGE_MIN_EXAMPLES = 42       # Minimum Trainingsbeispiele
RIDGE_MIN_TEST_DAYS = 14      # Minimum Testtage zum Vergleich
RIDGE_MIN_IMPROVEMENT = 0.90  # Modell muss 10% besser sein
brain_file = "brain.json"     # Dateiname für Persistierung
```

---

**Version**: 4.0.2
**Letzte Aktualisierung**: 2026-12-08  
**Author**: neisinger / beanOS Team
