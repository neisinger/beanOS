# beanOS v3.1.1 Release Notes

## Overview

**Release Date**: December 8, 2026  
**Main Commits**: 
- Stage 2: `4a0f934` - Learning status fixes
- Stage 3: `aaa1c5e`, `3d03bf4` - Pack prediction implementation
- Brain: `0d86b4e` - Weight persistence

**Status**: ✓ All code merged to `main` and pushed to origin

---

## What's New in v3.1.1

### Statistics and beanAI Hotfix
- **GETRÄNKE**: Correct umlaut title
- **A/B Navigation**: Statistics window switching now declares cache/state globals and resets cache safely
- **beanAI Layout**: Two-column DATA MATRIX and compact FORECAST remain within the 108-pixel content area

### beanAI Layout (Updated)
- **DATA MATRIX**: 148-pixel two-column layout for data, seasonal progress, and model status
- **FORECAST**: Compact engine label with the prediction right-aligned
- **Height**: All beanAI content remains above the 118-pixel footer
- **Navigation**: beanAI pauses the sleep timer while the console is open

### Stage 2: Ridge-Regression Learning (Fixed)
- **Status Logic Corrections**
  - "Modell": Only when Ridge is fully released (all 5 conditions met)
  - "Einfache Schätzung": Default when base forecast available (new devices)
  - "Zu wenig Daten": When neither method available
  - Removed misleading "Training läuft" label (no async training)

- **Model Status Display** 
  - The beanAI prediction page shows detailed conditions: "Modell: 23/42 Beispiele"
  - Or: "Modell nicht besser als Basis" when conditions fail
  - Character fixes: Replaced unsupported "Ø" with "MAE"

- **Extensive Debugging**
  - Training counts: test_training_count, full_training_count
  - MAE values: base vs model on identical test days
  - Data coverage: days with entries, merge requirements met
  - Memory: gc.mem_free() before/after, duration of longest step

### Stage 3: Pack Duration Prediction (New)
- **Pack Tracking**
  - Scans for latest `NEUE_PACKUNG:` entry (last one at same date wins)
  - Deduplicates day lines before summary
  - Tracks live counter for incomplete days

- **Calibration Factor k**
  - Median of last 3-5 valid completed packs
  - Bounded: 0.5–2.0
  - Requirements: ≥5 days duration, positive consumption, ≥80% coverage

- **Forecast**
  - Tomorrow: Reuses Stage 2 cached prediction
  - Later: 7-day weekday profile from last 28 completed days
  - Fallback: Mean of last 28 days if profile incomplete
  - Horizon: Maximum 120 days

- **Backtest**
  - Tested at 50% and 75% of previous pack durations
  - Only with data available at that time (no future packs/model)
  - Status: "Lokal kalibriert" only with ≥3 packs AND ≥10% MAE improvement
  - Displays: MAE in days + comparison period

### LED Activity Signal (New)
- GPIO 25 stays on while the beanAI console is open
- The LED turns off when leaving beanAI for another view

### Brain Persistence (New)
- **File**: `brain.json` stored in device root
- **What's Saved**
  - Ridge regression weights (11 floats, 6-decimal precision)
  - Training example count
  - Timestamp when trained
  - Feature count (consistency check)

- **Automatic Behavior**
  - **Save**: When model is newly released (all conditions met)
  - **Load**: On restart, if previously saved and still valid
  - **Invalidate**: On log change, date rollback, or manual reset

- **Example brain.json**
  ```json
  {
    "weights": [0.123456, 1.234567, -0.234567, ...],
    "training_count": 48,
    "timestamp": "1000",
    "feature_count": 11
  }
  ```

---

## Technical Details

### Ridge Regression Features (13 total)
1. Bias (constant)
2–8. One-hot encoding for each weekday (Mon–Sun)
9. Lag-2 (drinks 2 days ago)
10. Lag-7 (drinks 7 days ago)
11. 7-day rolling mean
12. Seasonal sine (annual cycle)
13. Seasonal cosine (annual cycle)

Seasonal weights are released only after at least 365 tracked days.

### Model Release Conditions (ALL must be true)
1. `test_training_count ≥ 42` - Enough examples to test
2. `ridge_common_count ≥ 14` - Enough overlapping test days
3. `base_mae > 0` - Base forecast works
4. `model_mae ≤ 0.90 * base_mae` - Model at least 10% better
5. `full_training_count ≥ 42` - Full Ridge solution stable

### Performance Targets
| Metric | Target | Status |
|--------|--------|--------|
| Heap overhead | ≤4 KiB | Measured on device |
| Step duration | ≤20 ms | Measured on device |
| Forecast horizon | 120 days | ✓ Implemented |
| Training threshold | ≥42 examples | ✓ Implemented |

---

## Testing

### Self-Tests Included
- Ridge training with synthetic 60-day data
- Weekday pattern verification
- Pack simulation and calibration
- Brain save/load cycle

### CPython Validation
- File: `tests/test_ridge_cpython.py`
- Identical Ridge algorithm as MicroPython
- Weights reproducible to rounding
- Predictions consistent

### Syntax Check
- `bean_app.py`: ✓ No errors
- Python 3.4+ compatible (MicroPython subset)

---

## Deployment Instructions

1. **Flash this code** to Badger2040 (replaces main.py with bean_app.py)
2. **Monitor DEBUG output** (enable DEBUG=True in code)
3. **Collect drink data**: Log ≥42 entries over multiple days
4. **Watch for model release**:
   - DEBUG: "Brain weights saved: 42+ examples"
   - beanAI prediction page: "Modell" appears instead of "Einfache Schätzung"
   - brain.json created in device root
5. **Test persistence**: Reboot device, verify "Modell" still shown
6. **Collect metrics**: Heap and timing on real hardware

---

## Known Limitations

- No async background training (synchronous during page draw)
- Maintenance intervals remain static (not learned)
- Brain weights only saved when model is released
- No encryption on brain.json (readable plaintext)

---

## Next Milestones

- [ ] Collect 42+ training examples on Badger2040
- [ ] Verify model release and brain.json creation
- [ ] Measure heap overhead and step duration
- [ ] Test weight persistence across reboots
- [x] Seasonal learning with annual sin/cos features (minimum 365 tracking days)
- [ ] Extend with time-of-day learning when device time becomes reliable

---

## Support

- **Issues**: Check DEBUG output on serial console
- **Data Reset**: Delete brain.json to force retraining
- **Fallback**: Device still works with base forecast if learning disabled

---

**Version**: 3.1.1
**Commit Hash**: 0d86b4e  
**Branches**: 
- `stage2-fixes`: Learning status corrections
- `stage3-implementation`: Pack prediction + brain persistence  
- `main`: All features merged

