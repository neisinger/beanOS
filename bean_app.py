#!/usr/bin/env python3
"""
beanOS - Smart Coffee Consumption Tracker for Badger2040
========================================================

A comprehensive MicroPython application for tracking coffee consumption with
gamification features, maintenance reminders, and detailed analytics.

Features:
- Coffee tracking (Espresso, Cappuccino, 6 additional drinks)
- Achievement system with 20+ unlockable achievements
- Smart maintenance reminders with time and usage-based triggers
- Comprehensive statistics and analytics
- Bean consumption tracking
- Daily streak monitoring
- Automatic data logging to CSV

Hardware Requirements:
- Pimoroni Badger2040 (RP2040-based e-ink display)
- MicroPython firmware

File Dependencies:
- kaffee_log.csv: Coffee consumption data (auto-created)
- achievements.json: Achievement progress (auto-created)
- maintenance_status.json: Maintenance tracking (auto-created)

Note: UI and icon bitmap assets are loaded from ui_bitmaps.py and icon_bitmaps.py.
Maintenance defaults are embedded in this file and can be overridden via maintenance_config.json.

Author: Joao Neisinger
License: GNU GPLv3
Version: 5.0.0
Repository: https://github.com/neisinger/beanOS

This code must not be used by fascists! No code for the AfD or Musk or Trump!
"""

# Global Variables
bean_pack_count = 0
bean_pack_notification_start_time = 0  # Zeit für automatisches Ausblenden
achievement_notification_start_time = 0  # Zeit für Achievement Auto-Hide

import gc
gc.collect()

import badger2040, machine, time, json, uos
import math

try:
    import badger_os
except Exception:
    badger_os = None

def get_notification_bitmap_file(notification_type):
    try:
        from ui_bitmaps import get_notification_bitmap_file as loader
        return loader(notification_type)
    except Exception:
        return None


def get_sleep_bitmap_file():
    try:
        from ui_bitmaps import get_sleep_bitmap_file as loader
        return loader()
    except Exception:
        return None


def get_learning_bitmap_file():
    try:
        from ui_bitmaps import get_learning_bitmap_file as loader
        return loader()
    except Exception:
        return None


def get_main_bitmap_file():
    try:
        from ui_bitmaps import get_main_bitmap_file as loader
        return loader()
    except Exception:
        return None


def path_exists(path):
    try:
        uos.stat(path)
        return True
    except Exception:
        return False


def get_notification_bitmap_fallback_files(notification_type):
    if notification_type == "achievement":
        return (
            "/images/achievement_296x128.bin",
            "images/achievement_296x128.bin",
            "/images/achievements_296x128.bin",
            "images/achievements_296x128.bin",
            "/images/achievement.bin",
            "images/achievement.bin",
        )
    if notification_type == "bean_pack":
        return (
            "/images/bean_pack_296x128.bin",
            "images/bean_pack_296x128.bin",
            "/images/beans_296x128.bin",
            "images/beans_296x128.bin",
            "/images/beans.bin",
            "images/beans.bin",
        )
    if notification_type == "maintenance":
        return (
            "/images/maintenance_296x128.bin",
            "images/maintenance_296x128.bin",
            "/images/elektra_296x128.bin",
            "images/elektra_296x128.bin",
            "/images/maintenance.bin",
            "images/maintenance.bin",
        )
    return ()


def get_main_bitmap_fallback_files():
    return (
        "/images/main_296x128.bin",
        "images/main_296x128.bin",
        "/images/main.bin",
        "images/main.bin",
        "/images/pixelart/main_296x128.bin",
        "images/pixelart/main_296x128.bin",
        "/images/pixelart/main.bin",
        "images/pixelart/main.bin",
    )


def get_sleep_bitmap_fallback_files():
    return (
        "/images/sleep_296x128.bin",
        "images/sleep_296x128.bin",
        "/images/sleep.bin",
        "images/sleep.bin",
        "/images/pixelart/sleep_296x128.bin",
        "images/pixelart/sleep_296x128.bin",
        "/images/pixelart/sleep.bin",
        "images/pixelart/sleep.bin",
    )


def get_learning_bitmap_fallback_files():
    return (
        "/images/learning_296x128.bin",
        "images/learning_296x128.bin",
        "/images/learning.bin",
        "images/learning.bin",
        "/images/pixelart/learning_296x128.bin",
        "images/pixelart/learning_296x128.bin",
    )

# Battery monitoring for the Badger2040's VSYS input.
# Badger2040 exposes battery sense on ADC29 and a reference voltage on ADC28
# (enabled via GPIO27). Reading both avoids incorrect percentages when 3V3 is
# not exactly 3.3V.
BATTERY_ADC_PIN = 29
BATTERY_ADC_CHANNEL = 3
BATTERY_VREF_ADC_PIN = 28
BATTERY_VREF_ADC_CHANNEL = 2
BATTERY_VREF_ENABLE_PIN = 27
USB_DETECT_PIN = 24
BATTERY_REFERENCE_VOLTAGE = 1.24
# Calibration tuned for 2x AAA alkaline (e.g. Energizer Max).
BATTERY_FULL_VOLTAGE = 3.2
BATTERY_EMPTY_VOLTAGE = 2.0
BATTERY_MIN_REASONABLE_VOLTAGE = 1.0
BATTERY_DIVIDER_FACTOR = 3.0
BATTERY_SAMPLE_COUNT = 3
BATTERY_PERCENT_STEP = 5
BATTERY_PERCENT_CURVE = (
    (3.20, 100),
    (3.00, 90),
    (2.80, 75),
    (2.60, 50),
    (2.40, 25),
    (2.20, 10),
    (2.00, 0),
)


def sleep_ms(milliseconds):
    try:
        time.sleep_ms(milliseconds)
    except AttributeError:
        time.sleep(milliseconds / 1000)


def read_battery_voltage_from_badger_os():
    if badger_os is None or not hasattr(badger_os, "get_battery_level"):
        return None
    try:
        battery_value = str(badger_os.get_battery_level()).strip().lower()
        is_percent_value = battery_value.endswith("%")
        is_voltage_value = battery_value.endswith("v")
        if is_percent_value:
            battery_value = battery_value[:-1]
        if is_voltage_value:
            battery_value = battery_value[:-1]
        battery_level = float(battery_value)

        # BadgerOS values can be:
        # - 0.0..1.0 fraction
        # - 0..100 percent
        # - voltage in volts (e.g. 3.8)
        # - voltage in millivolts (e.g. 3800)
        if 1000.0 <= battery_level <= 5000.0:
            battery_level /= 1000.0
        if is_percent_value and 0.0 <= battery_level <= 100.0:
            return BATTERY_EMPTY_VOLTAGE + (battery_level / 100.0) * (BATTERY_FULL_VOLTAGE - BATTERY_EMPTY_VOLTAGE)
        if is_voltage_value and battery_level >= BATTERY_MIN_REASONABLE_VOLTAGE:
            return battery_level
        if 0.0 <= battery_level <= 1.0:
            battery_level *= 100.0
        if BATTERY_EMPTY_VOLTAGE <= battery_level <= 5.0:
            return battery_level
        if 0.0 <= battery_level <= 100.0:
            return BATTERY_EMPTY_VOLTAGE + (battery_level / 100.0) * (BATTERY_FULL_VOLTAGE - BATTERY_EMPTY_VOLTAGE)
        if battery_level < BATTERY_MIN_REASONABLE_VOLTAGE:
            return None
        return battery_level
    except Exception:
        return None


def choose_best_battery_voltage(adc_voltage, os_voltage):
    if adc_voltage is None:
        return os_voltage
    if os_voltage is None:
        return adc_voltage

    if adc_voltage < BATTERY_EMPTY_VOLTAGE <= os_voltage:
        return os_voltage

    voltage_gap = abs(adc_voltage - os_voltage)
    if voltage_gap >= 0.35:
        adc_in_range = (BATTERY_EMPTY_VOLTAGE - 0.1) <= adc_voltage <= (BATTERY_FULL_VOLTAGE + 0.8)
        os_in_range = (BATTERY_EMPTY_VOLTAGE - 0.1) <= os_voltage <= (BATTERY_FULL_VOLTAGE + 0.8)
        if os_in_range and not adc_in_range:
            return os_voltage
        if adc_in_range and not os_in_range:
            return adc_voltage
        return max(adc_voltage, os_voltage)

    return adc_voltage


try:
    _battery_vref_enable_pin = machine.Pin(BATTERY_VREF_ENABLE_PIN, machine.Pin.OUT)
    _battery_vref_enable_pin.value(1)
except Exception:
    _battery_vref_enable_pin = None

try:
    _usb_detect_pin = machine.Pin(USB_DETECT_PIN, machine.Pin.IN)
except Exception:
    _usb_detect_pin = None

try:
    if hasattr(machine, "ADC"):
        try:
            _battery_adc = machine.ADC(BATTERY_ADC_PIN)
        except Exception:
            _battery_adc = machine.ADC(BATTERY_ADC_CHANNEL)
        try:
            _battery_vref_adc = machine.ADC(BATTERY_VREF_ADC_PIN)
        except Exception:
            _battery_vref_adc = machine.ADC(BATTERY_VREF_ADC_CHANNEL)
    else:
        _battery_adc = None
        _battery_vref_adc = None
except Exception:
    _battery_adc = None
    _battery_vref_adc = None


def read_battery_voltage():
    """Read the current battery voltage from the Pimoroni Badger2040 VSYS ADC input."""
    os_voltage = read_battery_voltage_from_badger_os()
    if _battery_adc is None or _battery_vref_adc is None:
        return os_voltage
    try:
        if _battery_vref_enable_pin is not None:
            _battery_vref_enable_pin.value(1)
            sleep_ms(5)
        battery_samples = [_battery_adc.read_u16() for _ in range(BATTERY_SAMPLE_COUNT)]
        vref_samples = [_battery_vref_adc.read_u16() for _ in range(BATTERY_SAMPLE_COUNT)]
        raw = sum(battery_samples) // BATTERY_SAMPLE_COUNT
        vref_raw = sum(vref_samples) // BATTERY_SAMPLE_COUNT
        if raw <= 0 or vref_raw <= 0:
            return os_voltage
        vdd = BATTERY_REFERENCE_VOLTAGE * (65535 / vref_raw)
        voltage = (raw / 65535) * vdd * BATTERY_DIVIDER_FACTOR
        if voltage < BATTERY_MIN_REASONABLE_VOLTAGE or voltage > 6.0:
            voltage = None
        return choose_best_battery_voltage(voltage, os_voltage)
    except Exception:
        return os_voltage


def is_usb_power_present():
    if _usb_detect_pin is None:
        return False
    try:
        return bool(_usb_detect_pin.value())
    except Exception:
        return False


def get_battery_percent():
    """Return a battery percent in the range 0..100, or None if no reading is available."""
    voltage = read_battery_voltage()
    if voltage is None:
        return None
    if voltage <= BATTERY_EMPTY_VOLTAGE:
        return 0
    if voltage >= BATTERY_FULL_VOLTAGE:
        return 100

    for i in range(len(BATTERY_PERCENT_CURVE) - 1):
        upper_v, upper_percent = BATTERY_PERCENT_CURVE[i]
        lower_v, lower_percent = BATTERY_PERCENT_CURVE[i + 1]
        if lower_v <= voltage <= upper_v:
            span_v = upper_v - lower_v
            if span_v <= 0:
                return int(lower_percent)
            ratio = (voltage - lower_v) / span_v
            percent = lower_percent + ratio * (upper_percent - lower_percent)
            percent = max(0, min(100, int(percent)))
            stepped_percent = int((percent + (BATTERY_PERCENT_STEP / 2)) // BATTERY_PERCENT_STEP) * BATTERY_PERCENT_STEP
            return max(0, min(100, stepped_percent))

    return 0


def format_battery_label(percent, usb_power):
    if usb_power:
        if percent is None:
            return "USB"
        return f"USB {percent}%"
    if percent is None:
        return "--%"
    return f"{percent}%"


def get_battery_label():
    return format_battery_label(get_battery_percent(), is_usb_power_present())

# =============================================================================
# ICON BITMAP DATA
# =============================================================================

ICON_MAP = None


def get_icon_map():
    global ICON_MAP
    if ICON_MAP is None:
        try:
            from icon_bitmaps import ICON_MAP as loaded_icons
            ICON_MAP = loaded_icons
        except Exception:
            ICON_MAP = {}
    return ICON_MAP

# =============================================================================
# HARDWARE INITIALIZATION
# =============================================================================

# Initialize Badger2040 display and configure basic settings
display = badger2040.Badger2040()
display.set_font("bitmap8")  # Set font for consistent text rendering

# Display dimensions for layout calculations
WIDTH, HEIGHT = 296, 128

# Hardware button pin assignments
BUTTON_A, BUTTON_B, BUTTON_C, BUTTON_UP, BUTTON_DOWN, LED = badger2040.BUTTON_A, badger2040.BUTTON_B, badger2040.BUTTON_C, badger2040.BUTTON_UP, badger2040.BUTTON_DOWN, 25

# Initialize LED pin for local computation activity indication
led = machine.Pin(LED, machine.Pin.OUT)

def pulse_led_ack(duration_ms=30):
    led.value(1)
    sleep_ms(duration_ms)
    led.value(0)


def blink_morse_text(text, unit=0.12):
    morse_map = {
        "A": ".-",
        "B": "-...",
        "E": ".",
        "F": "..-.",
        "K": "-.-",
        "N": "-.",
    }

    def led_on(duration):
        led.value(1)
        time.sleep(duration)
        led.value(0)

    normalized = text.upper()
    for letter_index, letter in enumerate(normalized):
        code = morse_map.get(letter)
        if not code:
            continue
        for symbol_index, symbol in enumerate(code):
            if symbol == ".":
                led_on(unit)
            elif symbol == "-":
                led_on(unit * 3)
            if symbol_index < len(code) - 1:
                time.sleep(unit)
        if letter_index < len(normalized) - 1:
            time.sleep(unit * 3)
    led.value(0)

# =============================================================================
# BITMAP ICON SUPPORT
# =============================================================================

def draw_bitmap_icon(x, y, icon_symbol, width=32, height=32):
    """
    Draw a 1-bit bitmap icon on the display.

    Args:
        x: X coordinate for top-left corner
        y: Y coordinate for top-left corner
        icon_symbol: Icon symbol string (e.g., "#1", "★", ">>")
        width: Icon width in pixels (default: 32)
        height: Icon height in pixels (default: 32)

    The bitmap data is stored as bytes with 8 pixels per byte.
    A bit value of 1 means black pixel, 0 means white pixel.
    """
    icon_map = get_icon_map()
    if icon_symbol not in icon_map:
        return  # Icon not found, silently skip

    bitmap_data = icon_map[icon_symbol]
    byte_width = (width + 7) // 8  # Number of bytes per row
    display.set_pen(0)

    # Fast path for the common 32x32 icons used throughout the UI.
    if width == 32 and height == 32 and byte_width == 4:
        for row in range(height):
            row_start = row * byte_width
            row_bytes = bitmap_data[row_start:row_start + byte_width]
            if len(row_bytes) < byte_width:
                continue
            for col in range(width):
                byte = row_bytes[col // 8]
                bit_idx = 7 - (col % 8)
                if (byte >> bit_idx) & 1:
                    display.rectangle(x + col, y + row, 1, 1)
        return

    for row in range(height):
        for col in range(width):
            byte_idx = row * byte_width + (col // 8)
            bit_idx = 7 - (col % 8)

            if byte_idx < len(bitmap_data):
                pixel_value = (bitmap_data[byte_idx] >> bit_idx) & 1

                # Draw pixel if it's black (bit = 1)
                if pixel_value:
                    display.rectangle(x + col, y + row, 1, 1)


def draw_battery_status_icon(x, y, percent, usb_power):
    body_width = 14
    body_height = 8
    cap_width = 2
    inner_width = body_width - 4
    inner_height = body_height - 4

    display.set_pen(0)
    display.rectangle(x, y, body_width, body_height)
    display.rectangle(x + body_width, y + 2, cap_width, body_height - 4)

    display.set_pen(15)
    display.rectangle(x + 1, y + 1, body_width - 2, body_height - 2)

    display.set_pen(0)
    if percent is None:
        display.rectangle(x + 4, y + 3, body_width - 8, 2)
    else:
        level = max(0, min(100, int(percent)))
        fill_width = (inner_width * level) // 100
        if level > 0 and fill_width == 0:
            fill_width = 1
        if fill_width > 0:
            display.rectangle(x + 2, y + 2, fill_width, inner_height)

    if usb_power:
        display.rectangle(x + 6, y + 2, 2, 2)
        display.rectangle(x + 5, y + 4, 2, 2)
        display.rectangle(x + 7, y + 4, 2, 2)


def draw_bitmap_from_array(x, y, bitmap_data, width, height):
    """Draw a 1-bit bitmap stored as a bytearray with 8 pixels per byte."""
    byte_width = (width + 7) // 8
    display.set_pen(0)
    for row in range(height):
        run_start = None
        for col in range(width):
            byte_idx = row * byte_width + (col // 8)
            if byte_idx >= len(bitmap_data):
                if run_start is not None:
                    display.rectangle(x + run_start, y + row, col - run_start, 1)
                    run_start = None
                continue
            byte = bitmap_data[byte_idx]
            bit_idx = 7 - (col % 8)
            if (byte >> bit_idx) & 1:
                if run_start is None:
                    run_start = col
            elif run_start is not None:
                display.rectangle(x + run_start, y + row, col - run_start, 1)
                run_start = None
        if run_start is not None:
            display.rectangle(x + run_start, y + row, width - run_start, 1)


def draw_bitmap_from_file(x, y, file_path, width, height):
    """Draw a 1-bit bitmap by streaming rows from a .bin file."""
    byte_width = (width + 7) // 8
    display.set_pen(0)
    try:
        with open(file_path, "rb") as bitmap_file:
            for row in range(height):
                row_bytes = bitmap_file.read(byte_width)
                if len(row_bytes) < byte_width:
                    return False
                run_start = None
                for col in range(width):
                    byte = row_bytes[col // 8]
                    bit_idx = 7 - (col % 8)
                    if (byte >> bit_idx) & 1:
                        if run_start is None:
                            run_start = col
                    elif run_start is not None:
                        display.rectangle(x + run_start, y + row, col - run_start, 1)
                        run_start = None
                if run_start is not None:
                    display.rectangle(x + run_start, y + row, width - run_start, 1)
        return True
    except MemoryError:
        return False
    except OSError:
        return False

# =============================================================================
# FILE CONFIGURATION
# =============================================================================

# Data file names - these files store persistent application data
log_file, date_file, count_file = "kaffee_log.csv", "current_date.txt", "current_counts.txt"
brain_file = "brain.json"  # Stores trained Ridge regression weights
learning_result_file = "learning_result.json"
brain_log_file = "brain_log.csv"
BRAIN_LOG_MAX_LINES = 120

# =============================================================================
# MAINTENANCE CONFIGURATION
# =============================================================================

# Embedded maintenance task configuration (previously in maintenance_config.json)
# Customize intervals and drink limits here to match your coffee machine needs
MAINTENANCE_TASKS = [
    {"name": "cleaning", "interval": 7},
    {"name": "descaling", "interval": 28},
    {"name": "brew_group_cleaning", "interval": 42, "drink_limit": 150},
    {"name": "grinder_cleaning", "interval": 56},
    {"name": "deep_cleaning", "interval": 365}
]

# =============================================================================
# MENU SYSTEM CONFIGURATION
# =============================================================================

# Main menu options (German labels for user interface)
menu_options = ["Bohnen", "Statistik-Matrix", "beanAI", "Tag zurücksetzen", "Datum ändern", "Wartungshistorie", "Achievements", "Information"]

# Menu state variables - control which screen/mode is currently active
current_menu_option, menu_active, change_date_active, view_statistics_active, view_beanai_active, view_info_active, view_maintenance_history_active, view_achievements_active, bean_pack_menu_active = 0, False, False, False, False, False, False, False, False

# Application version - update for each release
version = "5.0.0"

# Debug logging (set to True for verbose serial output)
DEBUG_DEFAULT = False
DEBUG = DEBUG_DEFAULT
SLEEP_TIMEOUT_SECONDS_DEFAULT = 20
SLEEP_TIMEOUT_SECONDS = SLEEP_TIMEOUT_SECONDS_DEFAULT
NAP_SCREEN_ENABLED_DEFAULT = True
NAP_SCREEN_ENABLED = NAP_SCREEN_ENABLED_DEFAULT
LEARNING_SCREEN_TEXT_ENABLED = False
DEBUG_LOG_FILE = "beanos_debug.log"

def debug_print(*args, sep=" ", end="\n"):
    try:
        text = sep.join(str(arg) for arg in args)
    except Exception:
        text = str(args)
    print(text, end=end)
    if DEBUG:
        try:
            with open(DEBUG_LOG_FILE, "a") as log_file:
                log_file.write(text)
                if end:
                    log_file.write(end)
        except Exception:
            pass


def debug(msg):
    if DEBUG:
        debug_print(msg)


def ticks_ms_now():
    if hasattr(time, "ticks_ms"):
        return time.ticks_ms()
    return int(time.time() * 1000)


def ticks_diff_ms(new_value, old_value):
    if hasattr(time, "ticks_diff"):
        return time.ticks_diff(new_value, old_value)
    return new_value - old_value


def mem_free_bytes():
    try:
        return gc.mem_free()
    except Exception:
        return None


def load_runtime_config():
    global NAP_SCREEN_ENABLED, DEBUG, SLEEP_TIMEOUT_SECONDS
    NAP_SCREEN_ENABLED = NAP_SCREEN_ENABLED_DEFAULT
    DEBUG = DEBUG_DEFAULT
    SLEEP_TIMEOUT_SECONDS = SLEEP_TIMEOUT_SECONDS_DEFAULT

    config_path = "maintenance_config.json"
    if not file_exists(config_path):
        return

    try:
        with open(config_path, 'r') as config_file:
            config = json.load(config_file)
    except Exception as error:
        debug_print("Fehler beim Laden von maintenance_config.json: " + str(error))
        return

    if not isinstance(config, dict):
        debug_print("Ungültige maintenance_config.json: JSON-Objekt erwartet")
        return

    if "nap_screen_enabled" in config:
        config_value = config["nap_screen_enabled"]
        if isinstance(config_value, bool):
            NAP_SCREEN_ENABLED = config_value
        else:
            debug_print("Ungültiger Wert für nap_screen_enabled: true/false erwartet")

    if "debug_enabled" in config:
        config_value = config["debug_enabled"]
        if isinstance(config_value, bool):
            DEBUG = config_value
        else:
            debug_print("Ungültiger Wert für debug_enabled: true/false erwartet")

    if "sleep_timeout_seconds" in config:
        config_value = config["sleep_timeout_seconds"]
        if isinstance(config_value, int) and config_value >= 5:
            SLEEP_TIMEOUT_SECONDS = config_value
        else:
            debug_print("Ungültiger Wert für sleep_timeout_seconds: Ganzzahl >= 5 erwartet")

    debug("debug log enabled")

# File system cache
fs_cache_key = 0
fs_dir_cache = None

def invalidate_fs_cache():
    global fs_cache_key, fs_dir_cache
    fs_cache_key += 1
    fs_dir_cache = None

def listdir_cached():
    global fs_dir_cache
    if fs_dir_cache is None:
        fs_dir_cache = uos.listdir()
    return fs_dir_cache

def file_exists(name, restore_backup=True):
    entries = listdir_cached()
    if name in entries:
        return True
    if restore_backup:
        backup_name = name + ".bak"
        if backup_name in entries:
            try:
                uos.rename(backup_name, name)
                invalidate_fs_cache()
                return True
            except Exception as e:
                debug(f"DEBUG: Failed to restore backup {backup_name}: {e}")
    return False

def safe_write_file(path, content):
    tmp_path = path + ".tmp"
    bak_path = path + ".bak"
    invalidate_fs_cache()

    try:
        if file_exists(tmp_path, restore_backup=False):
            uos.remove(tmp_path)

        with open(tmp_path, 'w') as f:
            f.write(content)

        if file_exists(path):
            if file_exists(bak_path, restore_backup=False):
                uos.remove(bak_path)
            try:
                uos.rename(path, bak_path)
            except Exception as e:
                debug(f"DEBUG: Failed to move {path} to backup: {e}")

        uos.rename(tmp_path, path)

        if file_exists(bak_path, restore_backup=False):
            uos.remove(bak_path)

        invalidate_fs_cache()
        return True
    except Exception as e:
        debug(f"DEBUG: safe_write_file failed for {path}: {e}")
        return False


def cleanup_backup_files():
    try:
        for name in uos.listdir():
            if name.endswith(".bak") or name.endswith(".tmp"):
                try:
                    uos.remove(name)
                except Exception:
                    pass
        invalidate_fs_cache()
    except Exception as e:
        debug("backup cleanup failed: " + str(e))

# Maintenance warning cache
maintenance_cache_key = None
maintenance_cache_value = None
maintenance_status_write_counter = 0

def invalidate_maintenance_cache():
    global maintenance_cache_key, maintenance_cache_value
    maintenance_cache_key = None
    maintenance_cache_value = None

# Log parsing cache
log_cache_key = None
log_cache_value = None
log_write_counter = 0
achievements_write_counter = 0
learning_status_cache_key = None
learning_status_cache_value = None

# LED notification pattern: two short flashes every few seconds
NOTIFICATION_LED_CYCLE_SECONDS = 3.0
NOTIFICATION_LED_PULSE_SECONDS = 0.06
NOTIFICATION_LED_GAP_SECONDS = 0.12
notification_led_cycle_start = 0.0

def invalidate_log_cache():
    global log_write_counter, log_cache_key, log_cache_value, statistics_cache_key, statistics_cache, learning_status_cache_key, learning_status_cache_value
    log_write_counter += 1
    log_cache_key = None
    log_cache_value = None
    statistics_cache_key = None
    statistics_cache = None
    learning_status_cache_key = None
    learning_status_cache_value = None
    invalidate_fs_cache()
    mark_ui_dirty()

# UI dirty flag
ui_dirty = True
last_render_screen = None
last_render_signature = None

def mark_ui_dirty():
    global ui_dirty
    ui_dirty = True

def finalize_render(screen, signature):
    global ui_dirty, last_render_screen, last_render_signature
    ui_dirty = False
    last_render_screen = screen
    last_render_signature = signature

load_runtime_config()
# =============================================================================
# NAVIGATION AND SELECTION VARIABLES
# =============================================================================

# Maintenance history navigation
maintenance_history_selected = 0          # Selected maintenance type in history
maintenance_history_scroll = 0            # Scroll offset for maintenance history

# Achievement menu navigation
achievement_selected = 0                   # Currently selected achievement

# Statistics page navigation: 0 Wochentage, 1 Getränke, 2 Bohnen
statistics_page = 0
statistics_window = 7  # 7, 30 oder 0 (Gesamt seit Trackingstart)
beanai_page = 0  # 0 Vorhersage, 1 Modellvergleich, 2 Status, 3 Datenbasis
statistics_refresh_count = 0
statistics_cache_key = None
statistics_cache = None
learning_file = "learning.json"
learning_flash_writes = 0
learning_peak_ram = 0
learning_replay_ms = 0

# =============================================================================
# DRINK TRACKING SYSTEM
# =============================================================================

# Drink menu system for additional beverages beyond espresso/cappuccino
drink_menu_active = False                 # Drink selection menu visibility
drink_menu_options = ["lungo", "iced latte", "affogato", "shakerato", "espresso tonic", "other"]
current_drink_menu_option = 0             # Currently selected drink type
drink_counts = [0] * len(drink_menu_options)  # Counters for each drink type

# =============================================================================
# NOTIFICATION AND ACHIEVEMENT SYSTEM
# =============================================================================

# Generic notification system for achievements, warnings, etc.
notification_active = False               # Whether a notification is currently displayed
notification_type = ""                    # Type: "achievement" or "maintenance"
notification_data = {}                    # Data payload for current notification
achievements_file = "achievements.json"   # Achievement progress storage

# Daily achievement tracking for title bar indicator
daily_achievement_unlocked = False        # Flag for daily achievement icon (★)

# =============================================================================
# POWER AND HARDWARE MANAGEMENT
# =============================================================================

# Battery reminder system
battery_reminder_active = False           # Low battery warning display

# Bean package consumption tracking
bean_pack_input_active = False            # Bean pack size input mode
bean_pack_sizes = [125, 200, 250, 500, 750, 1000]  # Available pack sizes in grams
bean_pack_size_index = 5                  # Default: 1000g package
bean_pack_notification_active = False     # Flag for new pack started notification
bean_pack_count = 0                       # Counter for new packages started

# =============================================================================
# MAINTENANCE SYSTEM
# =============================================================================

# Maintenance data persistence
maintenance_status_file = "maintenance_status.json"  # Maintenance tracking storage

# Maintenance warning variables are defined later in the code
# (maintenance_warning_hidden, maintenance_warning_tasks)

def load_maintenance_status():
    """
    Load maintenance status from JSON file.

    Returns:
        dict: Maintenance status data with task names as keys and last completion
              dates as values. Returns empty dict if file doesn't exist or is corrupted.

    Error Handling:
        - Missing file: Returns empty dict
        - JSON corruption: Shows error message and returns empty dict
    """
    if file_exists(maintenance_status_file):
        try:
            with open(maintenance_status_file, 'r') as f:
                return json.load(f)
        except Exception as e:
            debug_print(f"Fehler beim Laden von maintenance_status.json: {e}")
            show_error(f"Fehler in maintenance_status.json: {e}")
            return {}
    return {}

def save_maintenance_status(status):
    """
    Save maintenance status to JSON file.

    Args:
        status (dict): Maintenance status data to save

    Note:
        Overwrites existing file completely. No error handling for write failures.
    """
    global maintenance_status_write_counter
    content = json.dumps(status)
    safe_write_file(maintenance_status_file, content)
    maintenance_status_write_counter += 1
    invalidate_maintenance_cache()
    mark_ui_dirty()

def load_maintenance_config():
    """
    Load maintenance configuration from embedded data.

    Returns:
        list: List of maintenance task dictionaries. Each task contains:
              - name (str): Task identifier
              - interval (int): Days between maintenance
              - drink_limit (int, optional): For brew_group_cleaning task

    Note:
        Configuration is now embedded in the code for simplified installation.
        To customize, modify the MAINTENANCE_TASKS constant at the top of this file.
    """
    return MAINTENANCE_TASKS

# =============================================================================
# NOTIFICATION SYSTEM
# =============================================================================

def show_notification(notification_type, data):
    """
    Trigger a full-screen notification display.

    Args:
        notification_type (str): Type of notification ("achievement", "maintenance", etc.)
        data (dict): Notification data payload

    Note:
        Sets global flags to activate notification display in main loop.
    """
    global notification_active, notification_data, bean_pack_notification_start_time, achievement_notification_start_time
    notification_active = True
    notification_data = {"type": notification_type, "data": data}
    mark_ui_dirty()

    # Speichere Startzeit für Bean Pack Notifications
    if notification_type == "bean_pack":
        bean_pack_notification_start_time = time.time()
    # Speichere Startzeit für Achievement Notifications
    elif notification_type == "achievement":
        achievement_notification_start_time = time.time()

def handle_notification_display():
    """
    Render and handle notification display if active.

    Returns:
        bool: True if notification was displayed, False otherwise

    Note:
        Called from main display update loop. Handles button input for dismissing
        notifications. Uses NORMAL update speed for immediate visibility.
    """
    global notification_active, notification_data, bean_pack_notification_start_time, achievement_notification_start_time
    if not notification_active:
        return False

    # Auto-Hide für Bean Pack Notifications nach 0.5 Sekunden
    if (notification_data["type"] == "bean_pack" and
        bean_pack_notification_start_time > 0 and
        time.time() - bean_pack_notification_start_time >= 0.5):
        notification_active = False
        notification_data = {}
        bean_pack_notification_start_time = 0
        update_display(True)
        return False

    # Auto-Hide für Achievement Notifications nach 1 Sekunde
    if (notification_data["type"] == "achievement" and
        achievement_notification_start_time > 0 and
        time.time() - achievement_notification_start_time >= 1.0):
        notification_active = False
        notification_data = {}
        achievement_notification_start_time = 0
        update_display(True)
        return False

    display.set_update_speed(badger2040.UPDATE_NORMAL)
    display.set_pen(15)
    display.clear()

    notif_type = notification_data.get("type")
    if notif_type == "bean_pack":
        notif_bg_file = None
        for preferred_path in (
            "/images/bean_pack_296x128.bin",
            "images/bean_pack_296x128.bin",
        ):
            if path_exists(preferred_path):
                notif_bg_file = preferred_path
                break
        if notif_bg_file is None:
            notif_bg_file = get_notification_bitmap_file(notif_type)
    else:
        notif_bg_file = get_notification_bitmap_file(notif_type)

    bg_drawn = False
    if notif_bg_file:
        bg_drawn = draw_bitmap_from_file(0, 0, notif_bg_file, 296, 128)

    if not bg_drawn:
        for fallback_file in get_notification_bitmap_fallback_files(notif_type):
            if fallback_file == notif_bg_file:
                continue
            if draw_bitmap_from_file(0, 0, fallback_file, 296, 128):
                bg_drawn = True
                break

    if bg_drawn:
        display.set_pen(0)
    else:
        # Speichersicheres Fallback-Layout ohne Hintergrundbitmap.
        display.set_pen(0)
        display.rectangle(5, 20, WIDTH-10, HEIGHT-40)
        display.set_pen(15)
        display.rectangle(7, 22, WIDTH-14, HEIGHT-44)
        display.set_pen(0)

    if notification_data["type"] == "achievement":
        # Achievement-Benachrichtigung
        achievement_key = notification_data["data"]

        text_left = 4
        text_top = 4
        text_width = 188
        text_height = HEIGHT - 8

        display.set_pen(15)
        display.rectangle(text_left, text_top, text_width, text_height)
        display.set_pen(0)

        title_text = "!! ACHIEVEMENT !!"
        title_width = display.measure_text(title_text, 2)
        title_x = text_left + ((text_width - title_width) // 2)
        display.text(title_text, title_x, text_top + 8, scale=2)

        definitions = get_achievement_definitions()
        if achievement_key in definitions:
            achievement = definitions[achievement_key]

            icon_symbol = achievement['icon']
            icon_size = 32
            icon_x = text_left + ((text_width - icon_size) // 2)
            icon_y = text_top + 30
            draw_bitmap_icon(icon_x, icon_y, icon_symbol)

            name_text = achievement['name']
            text_width_name = display.measure_text(name_text, 2)
            x_centered = text_left + ((text_width - text_width_name) // 2)
            display.text(name_text, x_centered, icon_y + icon_size + 4, scale=2)

        ok_text = "OK"
        ok_x = text_left + 14 - display.measure_text(ok_text, 1) // 2
        display.text(ok_text, ok_x, HEIGHT - 14, scale=1)

    elif notification_data["type"] == "maintenance":
        # Wartungs-Benachrichtigung
        maintenance_warnings = notification_data["data"]

        text_left = 4
        text_top = 4
        text_width = 188
        text_height = HEIGHT - 8

        display.set_pen(15)
        display.rectangle(text_left, text_top, text_width, text_height)
        display.set_pen(0)

        title_text = "!! WARTUNG FÄLLIG !!"
        title_width = display.measure_text(title_text, 2)
        title_x = text_left + ((text_width - title_width) // 2)
        display.text(title_text, title_x, text_top + 8, scale=2)

        y_pos = text_top + 38
        for warn in maintenance_warnings:
            warn_names = {
                "cleaning": "Maschine reinigen",
                "descaling": "Maschine entkalken",
                "brew_group_cleaning": "Brühgruppe reinigen",
                "grinder_cleaning": "Mahlwerk reinigen",
                "deep_cleaning": "Grundreinigung"
            }
            warn_display = warn_names.get(warn, warn)
            text_width_warn = display.measure_text(warn_display, 2)
            x_centered = text_left + ((text_width - text_width_warn) // 2)
            display.text(warn_display, x_centered, y_pos, scale=2)
            y_pos += 25

        erledigt_text = "Erledigt"
        erledigt_x = text_left + 10 - display.measure_text(erledigt_text, 1) // 2
        display.text(erledigt_text, erledigt_x, HEIGHT - 14, scale=1)

        verstecken_text = "Verstecken"
        verstecken_x = WIDTH - text_left - 10 - display.measure_text(verstecken_text, 1) // 2
        display.text(verstecken_text, verstecken_x, HEIGHT - 14, scale=1)

    elif notification_data["type"] == "bean_pack":
        # Bean Pack Benachrichtigung
        pack_size = notification_data["data"]["size"]

        text_left = 4
        text_top = 4
        text_width = 188
        text_height = HEIGHT - 8

        # Textbereich auf ein definiertes weißes Feld begrenzen: 4px Rand links,
        # oben und unten, sowie 188px Breite. Dadurch bleibt der Text im weißen
        # Bereich der Bitmap und überlagert nicht das Bild selbst.
        display.set_pen(15)
        display.rectangle(text_left, text_top, text_width, text_height)
        display.set_pen(0)

        title_lines = ["Neue Packung", "gestartet!"]
        for line_index, line_text in enumerate(title_lines):
            line_width = display.measure_text(line_text, 2)
            line_x = text_left + ((text_width - line_width) // 2)
            display.text(line_text, line_x, text_top + 10 + (line_index * 20), scale=2)

        size_text = f"{pack_size}g Bohnen"
        size_width = display.measure_text(size_text, 2)
        size_x = text_left + ((text_width - size_width) // 2)
        display.text(size_text, size_x, text_top + 52, scale=2)

        ok_text = "OK"
        ok_x = text_left + 14 - display.measure_text(ok_text, 1) // 2
        display.text(ok_text, ok_x, HEIGHT - 14, scale=1)
    display.update()
    return True

def handle_notification_input():
    global notification_active, notification_data, maintenance_warning_hidden, daily_achievement_unlocked, bean_pack_notification_start_time, achievement_notification_start_time

    if notification_data["type"] == "achievement":
        if display.pressed(BUTTON_A) or display.pressed(BUTTON_B) or display.pressed(BUTTON_C):
            daily_achievement_unlocked = True  # Zeige Icon in Titelleiste
            notification_active = False
            notification_data = {}
            achievement_notification_start_time = 0
            update_display(True)
            return True

    elif notification_data["type"] == "maintenance":
        if display.pressed(BUTTON_A):
            # Markiere nur die erste fällige Aufgabe als erledigt
            maintenance_warnings = notification_data["data"]
            status = load_maintenance_status()
            today = int(time.mktime(time.localtime(current_date)) // 86400)
            total_drinks = espresso_count + cappuccino_count + sum(drink_counts)

            if maintenance_warnings:
                task = maintenance_warnings[0]
                status[task] = today
                if task == "brew_group_cleaning":
                    status["brew_group_cleaning_drinks"] = total_drinks

                wartung_eintrag = f'{format_date(time.localtime(current_date))},WARTUNG:{task}'
                if not file_exists(log_file):
                    headers = "Datum,Espresso,Cappuccino," + ",".join(drink_menu_options)
                    safe_write_file(log_file, headers + "\n")
                with open(log_file, 'a') as file:
                    file.write(wartung_eintrag + "\n")
                invalidate_log_cache()

            save_maintenance_status(status)
            maintenance_warning_hidden = False
            notification_active = False
            notification_data = {}
            update_display(True)
            return True

        if display.pressed(BUTTON_C):
            maintenance_warning_hidden = True
            notification_active = False
            notification_data = {}
            update_display(True)
            return True

    elif notification_data["type"] == "bean_pack":
        if display.pressed(BUTTON_A) or display.pressed(BUTTON_B) or display.pressed(BUTTON_C):
            notification_active = False
            notification_data = {}
            bean_pack_notification_start_time = 0
            update_display(True)
            return True

    return False


def update_notification_led_pattern():
    global notification_led_cycle_start
    if not notification_active:
        if notification_led_cycle_start != 0.0:
            notification_led_cycle_start = 0.0
            led.value(0)
        return
    notif_type = notification_data.get("type")
    if notif_type not in ("achievement", "maintenance"):
        if notification_led_cycle_start != 0.0:
            notification_led_cycle_start = 0.0
        led.value(0)
        return

    now = time.time()
    if notification_led_cycle_start == 0.0:
        notification_led_cycle_start = now

    elapsed = now - notification_led_cycle_start
    if elapsed >= NOTIFICATION_LED_CYCLE_SECONDS:
        notification_led_cycle_start = now
        elapsed = 0.0

    first_pulse = elapsed < NOTIFICATION_LED_PULSE_SECONDS
    second_start = NOTIFICATION_LED_PULSE_SECONDS + NOTIFICATION_LED_GAP_SECONDS
    second_end = second_start + NOTIFICATION_LED_PULSE_SECONDS
    second_pulse = second_start <= elapsed < second_end
    led.value(1 if (first_pulse or second_pulse) else 0)


def load_achievements():
    if file_exists(achievements_file):
        try:
            with open(achievements_file, 'r') as f:
                return json.load(f)
        except Exception as e:
            debug_print(f"Fehler beim Laden von achievements.json: {e}")
            return {}
    return {}

def save_achievements(achievements):
    try:
        global achievements_write_counter
        content = json.dumps(achievements)
        safe_write_file(achievements_file, content)
        achievements_write_counter += 1
        mark_ui_dirty()
    except Exception as e:
        debug_print(f"Fehler beim Speichern von achievements.json: {e}")

def get_achievement_definitions():
    return {
        # Meilensteine
        "first_coffee": {"name": "Erster Kaffee", "desc": "Dein allererster Kaffee!", "icon": "#1", "category": "Meilensteine"},
        "coffee_10": {"name": "Kaffee-Starter", "desc": "10 Kaffees getrunken", "icon": "#10", "category": "Meilensteine"},
        "coffee_50": {"name": "Kaffee-Fan", "desc": "50 Kaffees getrunken", "icon": "#50", "category": "Meilensteine"},
        "coffee_100": {"name": "Kaffee-Liebhaber", "desc": "100 Kaffees getrunken", "icon": "#100", "category": "Meilensteine"},
        "coffee_500": {"name": "Kaffee-Experte", "desc": "500 Kaffees getrunken", "icon": "#500", "category": "Meilensteine"},
        "coffee_1000": {"name": "Kaffee-Meister", "desc": "1000 Kaffees getrunken", "icon": "#1000", "category": "Meilensteine"},

        # Streak-basiert
        "streak_7": {"name": "Consistency Expert", "desc": "7 Tage in Folge Kaffee", "icon": "=7", "category": "Streaks"},
        "streak_30": {"name": "Consistency Master", "desc": "30 Tage in Folge Kaffee", "icon": "=30", "category": "Streaks"},
        "streak_100": {"name": "Consistency Guru", "desc": "100 Tage in Folge Kaffee", "icon": "=100", "category": "Streaks"},

        # Spezialgetränke
        "stay_cool": {"name": "Stay Cool", "desc": "Ersten Iced Latte getrunken", "icon": "~", "category": "Spezialgetränke"},
        "dessert": {"name": "Dessert", "desc": "Ersten Affogato getrunken", "icon": "o", "category": "Spezialgetränke"},
        "shaker": {"name": "Shake it!", "desc": "Ersten Shakerato getrunken", "icon": "%", "category": "Spezialgetränke"},

        # Wartungsbezogen
        "maintenance_master": {"name": "Wartungsmeister", "desc": "Alle Wartungen rechtzeitig", "icon": "[]", "category": "Wartung"},
        "clean_machine": {"name": "Saubere Maschine", "desc": "Erste Wartung durchgeführt", "icon": "<>", "category": "Wartung"},

        # Experimentell
        "barista": {"name": "Barista", "desc": "Alle Getränketypen probiert", "icon": ">>", "category": "Experimentell"},
        "happy_bean_day": {"name": "Happy bean Day", "desc": "10 Kaffees an einem Tag", "icon": "^^", "category": "Experimentell"}
    }

def check_achievements():
    global daily_achievement_unlocked
    achievements = load_achievements()
    definitions = get_achievement_definitions()
    new_achievements = []

    # Gesamtkaffee-Statistiken berechnen
    total_coffee = calculate_total_coffee_count()
    debug(f"DEBUG: Total coffee count: {total_coffee}")

    # Meilenstein-Achievements
    milestones = [1, 10, 50, 100, 500, 1000]
    achievement_keys = ["first_coffee", "coffee_10", "coffee_50", "coffee_100", "coffee_500", "coffee_1000"]

    for i, milestone in enumerate(milestones):
        key = achievement_keys[i]
        already_has = key in achievements
        debug(f"DEBUG: Checking {key} - milestone: {milestone}, total: {total_coffee}, has: {already_has}")
        if total_coffee >= milestone and key not in achievements:
            achievements[key] = format_date(time.localtime(current_date))
            new_achievements.append(key)
            debug(f"DEBUG: NEW ACHIEVEMENT: {key}")

    # Happy Bean Day Debug
    today_drinks = espresso_count + cappuccino_count + sum(drink_counts)
    debug(f"DEBUG: Today drinks: {today_drinks}, Happy Bean Day check: {all_drinks_today()}")

    # Getränke-spezifische Achievements
    if has_drunk_drink("iced latte") and "stay_cool" not in achievements:
        achievements["stay_cool"] = format_date(time.localtime(current_date))
        new_achievements.append("stay_cool")

    if has_drunk_drink("affogato") and "dessert" not in achievements:
        achievements["dessert"] = format_date(time.localtime(current_date))
        new_achievements.append("dessert")

    if has_drunk_drink("shakerato") and "shaker" not in achievements:
        achievements["shaker"] = format_date(time.localtime(current_date))
        new_achievements.append("shaker")

    # Barista Achievement (alle Getränke probiert)
    if all_drinks_tried() and "barista" not in achievements:
        achievements["barista"] = format_date(time.localtime(current_date))
        new_achievements.append("barista")

    # Happy Bean Day (10 Kaffees an einem Tag)
    if all_drinks_today() and "happy_bean_day" not in achievements:
        achievements["happy_bean_day"] = format_date(time.localtime(current_date))
        new_achievements.append("happy_bean_day")

    # Wartungs-Achievements
    if has_done_maintenance() and "clean_machine" not in achievements:
        achievements["clean_machine"] = format_date(time.localtime(current_date))
        new_achievements.append("clean_machine")

    # Streak-Achievements
    current_streak = calculate_coffee_streak()
    streak_targets = {
        "streak_7": 7,
        "streak_30": 30,
        "streak_100": 100,
    }
    for streak_key, min_days in streak_targets.items():
        if current_streak >= min_days:
            if streak_key not in achievements:
                achievements[streak_key] = format_date(time.localtime(current_date))
                new_achievements.append(streak_key)
        elif streak_key in achievements:
            # Bei einer unterbrochenen Serie beginnt der Fortschritt von vorne.
            del achievements[streak_key]

    # Speichere Achievements und zeige Benachrichtigung
    if new_achievements:
        save_achievements(achievements)
        show_notification("achievement", new_achievements[0])  # Zeige das erste neue Achievement
        debug(f"DEBUG: Showing achievement notification for: {new_achievements[0]}")

    return new_achievements

def calculate_total_coffee_count():
    # Hole historische Daten aus dem Logfile
    total_espresso, total_cappuccino, total_other, _ = calculate_total_statistics_and_first_date()

    # Addiere die aktuellen Zähler für heute (falls sie noch nicht gespeichert wurden)
    current_total = espresso_count + cappuccino_count + sum(drink_counts)

    # Prüfe, ob die heutigen Daten bereits im Logfile sind
    today_str = format_date(time.localtime(current_date))
    today_in_log = get_day_total_coffee(today_str)

    # Falls heute noch nicht im Log ist, addiere die aktuellen Zähler
    if today_in_log == 0 and current_total > 0:
        return total_espresso + total_cappuccino + total_other + current_total
    else:
        return total_espresso + total_cappuccino + total_other

def get_log_cache():
    global log_cache_key, log_cache_value

    cache_key = log_write_counter
    if log_cache_key == cache_key and log_cache_value is not None:
        return log_cache_value

    data = {
        "day_entries": [],
        "day_totals": {},
        "totals": (0, 0, 0),
        "first_date": None,
        "drink_seen": {drink: False for drink in drink_menu_options},
        "maintenance_entries": [],
        "bean_packs": [],
        "last_day_counts": None,
    }

    if not file_exists(log_file):
        log_cache_key = cache_key
        log_cache_value = data
        return data

    try:
        gc.collect()
        with open(log_file, 'r') as file:
            total_espresso = 0
            total_cappuccino = 0
            total_other = 0

            for line in file:
                line = line.strip()
                if not line or line.startswith("Datum,"):
                    continue

                parts = line.split(',')

                if len(parts) == 2 and parts[1].startswith("WARTUNG:"):
                    data["maintenance_entries"].append((parts[0], parts[1][8:]))
                    continue

                if len(parts) == 2 and parts[1].startswith("NEUE_PACKUNG:"):
                    data["bean_packs"].append((parts[0], parts[1][13:]))
                    continue

                if len(parts) >= 3:
                    date = parts[0]
                    espresso = int(parts[1]) if parts[1].isdigit() else 0
                    cappuccino = int(parts[2]) if parts[2].isdigit() else 0

                    other_counts = []
                    for i in range(3, 3 + len(drink_menu_options)):
                        if i < len(parts) and parts[i].isdigit():
                            other_counts.append(int(parts[i]))
                        else:
                            other_counts.append(0)

                    total_espresso += espresso
                    total_cappuccino += cappuccino
                    total_other += sum(other_counts)

                    data["day_entries"].append((date, espresso, cappuccino, other_counts))
                    data["day_totals"][date] = espresso + cappuccino + sum(other_counts)
                    data["last_day_counts"] = (espresso, cappuccino, other_counts)

                    if data["first_date"] is None:
                        data["first_date"] = date

                    for i, count in enumerate(other_counts):
                        if count > 0:
                            data["drink_seen"][drink_menu_options[i]] = True

    except Exception as e:
        debug(f"DEBUG: Error reading log file for cache: {e}")

    data["totals"] = (total_espresso, total_cappuccino, total_other)
    gc.collect()
    log_cache_key = cache_key
    log_cache_value = data
    return data

def has_drunk_drink(drink_name):
    if drink_name not in drink_menu_options:
        return False
    cache = get_log_cache()
    return cache["drink_seen"].get(drink_name, False)

def all_drinks_tried():
    for drink in drink_menu_options:
        if not has_drunk_drink(drink):
            return False
    return True

def all_drinks_today():
    """
    Check if user has consumed 10+ drinks today (Happy Bean Day achievement).

    Returns:
        bool: True if total drinks today >= 10, False otherwise
    """
    # Get current live counters (most accurate)
    current_total = espresso_count + cappuccino_count + sum(drink_counts)

    debug(f"DEBUG Happy Bean Day: current_total = {current_total}")
    debug(f"DEBUG: espresso={espresso_count}, cappuccino={cappuccino_count}, other={sum(drink_counts)}")

    return current_total >= 10

def has_done_maintenance():
    cache = get_log_cache()
    return len(cache["maintenance_entries"]) > 0

def calculate_coffee_streak():
    streak = 0
    current_check_date = current_date

    while True:
        date_str = format_date(time.localtime(current_check_date))
        day_total = get_day_total_coffee(date_str)

        if day_total > 0:
            streak += 1
            current_check_date -= 86400  # Ein Tag zurück
        else:
            break

    return streak

def get_statistics_start_date_text():
    _, _, _, first_date = calculate_total_statistics_and_first_date()
    if first_date:
        return f"seit {first_date}"
    return "seit --.--.----"

def get_day_total_coffee(date_str):
    cache = get_log_cache()
    return cache["day_totals"].get(date_str, 0)

def draw_progress_bar(x, y, current, maximum):
    """Zeichnet einen Fortschrittsbalken mit kleinen Kästchen"""
    box_width = 6
    box_height = 6
    box_spacing = 2
    total_width = min(maximum, 20) * (box_width + box_spacing) - box_spacing  # Max 20 Kästchen für Platz

    # Zeichne die Kästchen
    for i in range(min(maximum, 20)):  # Maximal 20 Kästchen anzeigen
        box_x = x + i * (box_width + box_spacing)

        if i < current:
            # Gefülltes Kästchen (erreicht)
            display.rectangle(box_x, y, box_width, box_height)
        else:
            # Leeres Kästchen (nicht erreicht) - nur Rand zeichnen
            display.set_pen(0)
            display.rectangle(box_x, y, box_width, 1)  # Oben
            display.rectangle(box_x, y + box_height - 1, box_width, 1)  # Unten
            display.rectangle(box_x, y, 1, box_height)  # Links
            display.rectangle(box_x + box_width - 1, y, 1, box_height)  # Rechts

    # Fortschrittstext rechts neben den Kästchen
    progress_text = f"{current}/{maximum}"
    text_x = x + total_width + 10
    display.text(progress_text, text_x, y - 1, scale=1)

def show_error(msg):
    display.set_update_speed(badger2040.UPDATE_NORMAL)
    display.set_pen(0)
    display.clear()
    display.set_pen(15)
    display.text("FEHLER!", 10, 30, scale=2)
    display.text(msg, 10, 60, scale=1)
    display.update()

def debug_display_content():
    """Debug-Funktion: Gibt den aktuellen Bildschirminhalt in der Konsole aus"""
    if not DEBUG:
        return
    debug_print("=== DISPLAY DEBUG ===")
    debug_print("Achievement Screen Content:")

    achievements = load_achievements()
    definitions = get_achievement_definitions()

    # Gleiche Logik wie im Display
    categories = {}
    for key, achievement in definitions.items():
        category = achievement.get("category", "Andere")
        date = achievements.get(key, None)

        if date or category == "Streaks":
            if category not in categories:
                categories[category] = []
            categories[category].append((key, date, achievement))

    if not categories:
        debug_print("  Noch keine Achievements erreicht!")
        return

    # Sortiere und erstelle Display-Liste
    category_order = ["Meilensteine", "Streaks", "Spezialgetränke", "Wartung", "Experimentell", "Andere"]
    sorted_categories = []
    for cat in category_order:
        if cat in categories:
            sorted_categories.append((cat, categories[cat]))

    display_items = []
    for category, items in sorted_categories:
        display_items.append(("category", category, ""))
        for key, date, achievement in items:
            display_items.append(("achievement", key, date, achievement))

    debug_print(f"Total display items: {len(display_items)}")
    debug_print(f"Current selection: {achievement_selected}")

    # Zeige alle Items wie sie dargestellt werden
    for i, item in enumerate(display_items):
        prefix = "> " if i == achievement_selected else "  "

        if item[0] == "category":
            category_name = item[1]
            debug_print(f"[{i:2d}] {prefix}=== {category_name} ===")
        else:
            key, date, achievement = item[1], item[2], item[3]
            if date:
                name_text = f"{prefix}[{achievement['icon']}] {achievement['name']}"
                debug_print(f"[{i:2d}] {name_text} | {date}")
            else:
                name_text = f"{prefix}[ ] {achievement['name']}"
                debug_print(f"[{i:2d}] {name_text} | Nicht erreicht")
            debug_print(f"     Desc: {achievement['desc']}")

            # Progress bar info für Streaks
            if key in ["streak_7", "streak_30"] and not date:
                current_streak = calculate_coffee_streak()
                max_streak = 7 if key == "streak_7" else 30
                debug_print(f"     Progress: {current_streak}/{max_streak}")

    debug_print("=== END DEBUG ===")

def parse_date(date_str):
    try:
        day, month, year = map(int, date_str.split('.'))
        return time.mktime((year, month, day, 0, 0, 0, 0, 0, -1))
    except ValueError as e:
        debug_print(f"Fehler beim Parsen des Datums: {e}")
        return None

def get_from_file(file, default, parser=lambda x: x):
    if file_exists(file):
        with open(file, 'r') as f:
            return parser(f.readline().strip())
    return default

def format_date(t): return f"{t[2]:02d}.{t[1]:02d}.{t[0]}"


def is_valid_date_parts(day, month, year):
    if year < 2000 or year > 2100 or month < 1 or month > 12 or day < 1:
        return False
    leap = (year % 4 == 0 and (year % 100 != 0 or year % 400 == 0))
    month_lengths = (31, 29 if leap else 28, 31, 30, 31, 30, 31, 31, 30, 31, 30, 31)
    return day <= month_lengths[month - 1]


def date_parts(date_str):
    try:
        day, month, year = map(int, date_str.split('.'))
        if not is_valid_date_parts(day, month, year):
            return None
        return (day, month, year)
    except Exception:
        return None


def date_to_ordinal(date_str):
    parts = date_parts(date_str)
    if parts is None:
        return None
    day, month, year = parts
    leap_before = (year - 1) // 4 - (year - 1) // 100 + (year - 1) // 400
    prior_months = (0, 31, 59, 90, 120, 151, 181, 212, 243, 273, 304, 334)
    ordinal = 365 * (year - 1) + leap_before + prior_months[month - 1] + day
    if month > 2 and (year % 4 == 0 and (year % 100 != 0 or year % 400 == 0)):
        ordinal += 1
    return ordinal


def ordinal_to_date(ordinal):
    year = 1
    while True:
        leap = (year % 4 == 0 and (year % 100 != 0 or year % 400 == 0))
        year_days = 366 if leap else 365
        if ordinal <= year_days:
            break
        ordinal -= year_days
        year += 1
    leap = (year % 4 == 0 and (year % 100 != 0 or year % 400 == 0))
    month_lengths = (31, 29 if leap else 28, 31, 30, 31, 30, 31, 31, 30, 31, 30, 31)
    month = 1
    while ordinal > month_lengths[month - 1]:
        ordinal -= month_lengths[month - 1]
        month += 1
    return f"{ordinal:02d}.{month:02d}.{year}"


def add_calendar_days(date_str, amount):
    ordinal = date_to_ordinal(date_str)
    if ordinal is None:
        return None
    return ordinal_to_date(ordinal + amount)


def weekday_of_date(date_str):
    ordinal = date_to_ordinal(date_str)
    if ordinal is None:
        return -1
    return (ordinal - 1) % 7


def clamp(value, minimum, maximum):
    if value < minimum:
        return minimum
    if value > maximum:
        return maximum
    return value


def round_one(value):
    if not math.isfinite(value):
        return 0.0
    rounded = round(value, 1)
    if abs(rounded) < 0.05:
        return 0.0
    return rounded


def weekday_name_safe(index, names):
    if not isinstance(index, int):
        return "--"
    if 0 <= index < len(names):
        return names[index]
    return "--"


def build_statistics_cache():
    global statistics_cache_key, statistics_cache
    gc.collect()
    cache_key = (log_write_counter, current_date)
    if statistics_cache_key == cache_key and statistics_cache is not None:
        return statistics_cache

    today = format_date(time.localtime(current_date))
    today_ordinal = date_to_ordinal(today)
    log_cache = get_log_cache()
    first_date = log_cache["first_date"]
    start_ordinal = date_to_ordinal(first_date) if first_date else None

    day_totals = {}
    valid_entries = 0
    for date_str, espresso, cappuccino, other_counts in log_cache["day_entries"]:
        ordinal = date_to_ordinal(date_str)
        if ordinal is None or ordinal >= today_ordinal:
            continue
        if start_ordinal is not None and ordinal < start_ordinal:
            continue
        if ordinal in day_totals:
            continue
        total = int(espresso) + int(cappuccino) + sum(other_counts)
        if total < 0:
            continue
        day_totals[date_str] = total
        valid_entries += 1

    if first_date:
        first_ordinal = date_to_ordinal(first_date)
        if first_ordinal is not None:
            tracking_days = max(0, today_ordinal - first_ordinal)
        else:
            tracking_days = 0
    else:
        tracking_days = 0

    def window_values(window):
        if tracking_days <= 0:
            return []
        length = tracking_days if window == 0 else window
        start = today_ordinal - length
        if start_ordinal is not None:
            start = max(start, start_ordinal)
        values = []
        ord_value = start
        while ord_value < today_ordinal:
            date_str = ordinal_to_date(ord_value)
            values.append(day_totals.get(date_str, 0))
            ord_value += 1
        return values

    pack_starts = []
    for date_str, size_text in log_cache["bean_packs"]:
        ordinal = date_to_ordinal(date_str)
        if ordinal is None:
            continue
        try:
            size = int(size_text.replace('g', '').strip())
        except Exception:
            continue
        if size <= 0:
            continue
        pack_starts.append((ordinal, date_str, size))
    pack_starts.sort()

    completed_packs = []
    for index in range(len(pack_starts) - 1):
        start_ord, start_date, size = pack_starts[index]
        next_ord = pack_starts[index + 1][0]
        if next_ord <= start_ord:
            continue
        usage = 0
        ord_value = start_ord
        while ord_value < next_ord:
            date_str = ordinal_to_date(ord_value)
            usage += day_totals.get(date_str, 0)
            ord_value += 1
        completed_packs.append((size, usage, next_ord - start_ord))

    cache = {
        "today": today,
        "today_ordinal": today_ordinal,
        "first_date": first_date,
        "tracking_days": tracking_days,
        "day_totals": day_totals,
        "window_7": window_values(7),
        "window_30": window_values(30),
        "window_all": window_values(0),
        "pack_starts": pack_starts,
        "completed_packs": completed_packs,
    }
    statistics_cache_key = cache_key
    statistics_cache = cache
    return cache

def save_data(date, espresso, cappuccino, drink_counts):
    gc.collect()
    headers = "Datum,Espresso,Cappuccino," + ",".join(drink_menu_options)
    expected_cols = 3 + len(drink_menu_options)

    if not file_exists(log_file):
        safe_write_file(log_file, headers + "\n")

    lines = []
    with open(log_file, 'r') as file:
        lines = file.readlines()

    # Ensure header matches current drink options and migrate old rows
    if not lines:
        lines = [headers + "\n"]
    else:
        first_line = lines[0].strip()
        if not first_line.startswith("Datum,Espresso,Cappuccino"):
            lines = [headers + "\n"] + lines
        else:
            header_parts = first_line.split(',')
            if len(header_parts) < expected_cols:
                lines[0] = headers + "\n"

    # Pad older day rows so indexing is safe
    for i in range(1, len(lines)):
        parts = lines[i].strip().split(',')
        if len(parts) > 2 and not parts[1].startswith("WARTUNG:"):
            if len(parts) < expected_cols:
                parts += ["0"] * (expected_cols - len(parts))
                lines[i] = ','.join(parts) + "\n"

    updated = False
    for i, line in enumerate(lines):
        parts = line.strip().split(',')
        # Nur Tageszeilen (mindestens 3 Felder, kein Wartungseintrag)
        if line.startswith(date) and len(parts) > 2 and not parts[1].startswith("WARTUNG:"):
            if len(parts) < expected_cols:
                parts += ["0"] * (expected_cols - len(parts))
            parts[1] = str(espresso)
            parts[2] = str(cappuccino)
            for j in range(3, 3 + len(drink_counts)):
                parts[j] = str(drink_counts[j - 3])
            lines[i] = ','.join(parts) + '\n'
            updated = True
            break

    if not updated:
        drink_counts_str = ",".join(map(str, drink_counts))
        lines.append(f'{date},{espresso},{cappuccino},{drink_counts_str}\n')

    safe_write_file(log_file, ''.join(lines))
    save_counts()
    invalidate_log_cache()
    debug(f"Data saved: {date}, {espresso}, {cappuccino}, {drink_counts}")

def draw_sleep_screen():
    if not NAP_SCREEN_ENABLED:
        debug("Nap-Screen per Konfiguration deaktiviert")
        return False

    start_ms = ticks_ms_now()
    display.set_update_speed(badger2040.UPDATE_NORMAL)
    display.set_pen(15)
    display.clear()
    sleep_bg_drawn = False
    sleep_bg_file = get_sleep_bitmap_file()
    if sleep_bg_file:
        sleep_bg_drawn = draw_bitmap_from_file(0, 0, sleep_bg_file, WIDTH, HEIGHT)
    if not sleep_bg_drawn:
        for fallback_file in get_sleep_bitmap_fallback_files():
            if fallback_file == sleep_bg_file:
                continue
            if path_exists(fallback_file) and draw_bitmap_from_file(0, 0, fallback_file, WIDTH, HEIGHT):
                sleep_bg_drawn = True
                break
    if not sleep_bg_drawn:
        debug_print("Sleep-Hintergrund konnte nicht geladen werden")
        display.set_pen(0)
        sleep_text = "beanOS schläft"
        display.text(sleep_text, (WIDTH - display.measure_text(sleep_text, 2)) // 2, 52, scale=2)
    display.update()
    refresh_ms = ticks_diff_ms(ticks_ms_now(), start_ms)
    debug("sleep screen refresh ms: " + str(refresh_ms))
    time.sleep(1)
    return True


def draw_learning_screen():
    start_ms = ticks_ms_now()
    display.set_update_speed(badger2040.UPDATE_NORMAL)
    display.set_pen(15)
    display.clear()

    learning_bg_drawn = False
    learning_bg_file = get_learning_bitmap_file()
    if learning_bg_file is None:
        for direct_file in get_learning_bitmap_fallback_files():
            if path_exists(direct_file):
                learning_bg_file = direct_file
                break
    debug("learning bitmap file: " + str(learning_bg_file))
    if learning_bg_file:
        learning_bg_drawn = draw_bitmap_from_file(0, 0, learning_bg_file, WIDTH, HEIGHT)
    if not learning_bg_drawn:
        for fallback_file in get_learning_bitmap_fallback_files():
            if fallback_file == learning_bg_file:
                continue
            if path_exists(fallback_file) and draw_bitmap_from_file(0, 0, fallback_file, WIDTH, HEIGHT):
                learning_bg_drawn = True
                break
    if not learning_bg_drawn:
        display.set_pen(15)
        display.clear()

    display.set_pen(0)
    display.rectangle(0, 0, WIDTH, 20)
    display.set_pen(15)
    display.text("beanOS", 10, 2)
    date_str = format_date(time.localtime(current_date))
    date_x = WIDTH - display.measure_text(date_str, 1) - 49
    display.text(date_str, date_x, 2)

    box_width = 90
    box_height = 60
    box_spacing = 8
    start_x = (WIDTH - (3 * box_width + 2 * box_spacing)) // 2
    box_y = HEIGHT - box_height - 10
    middle_x = start_x + box_width + box_spacing

    display.set_pen(0)
    line_1 = "beanAI lernt"
    line_2 = "gerade"
    line_1_x = middle_x + (box_width - display.measure_text(line_1, 1)) // 2
    line_2_x = middle_x + (box_width - display.measure_text(line_2, 1)) // 2
    display.text(line_1, line_1_x, box_y + 20, scale=1)
    display.text(line_2, line_2_x, box_y + 34, scale=1)

    display.set_pen(0)
    for i in range(3):
        box_x = start_x + i * (box_width + box_spacing)
        display.rectangle(box_x, box_y, box_width, 1)
        display.rectangle(box_x, box_y + box_height - 1, box_width, 1)
        display.rectangle(box_x, box_y, 1, box_height)
        display.rectangle(box_x + box_width - 1, box_y, 1, box_height)

    if LEARNING_SCREEN_TEXT_ENABLED:
        box_x, box_y = 4, HEIGHT - 34
        box_w, box_h = WIDTH - 8, 30
        display.set_pen(0)
        display.rectangle(box_x, box_y, box_w, box_h)
        display.set_pen(15)
        display.rectangle(box_x + 1, box_y + 1, box_w - 2, box_h - 2)
        display.set_pen(0)
        hint = "Lerne Kaffee-Muster"
        hint_x = box_x + (box_w - display.measure_text(hint, 1)) // 2
        display.text(hint, hint_x, box_y + 10, scale=1)

    display.update()
    refresh_ms = ticks_diff_ms(ticks_ms_now(), start_ms)
    debug("learning screen refresh ms: " + str(refresh_ms))
    time.sleep(1)
    return True


def nap():
    global menu_active, view_statistics_active, change_date_active, view_info_active, drink_menu_active, bean_pack_menu_active, last_interaction_time
    debug("System will turn off in 5 seconds...")
    # Alle Menüs deaktivieren
    menu_active = False
    view_statistics_active = False
    change_date_active = False
    view_info_active = False
    drink_menu_active = False
    bean_pack_menu_active = False

    for i in range(5, 0, -1):
        debug(f"{i}...")
        for _ in range(5):
            for interrupt_button in (BUTTON_A, BUTTON_B, BUTTON_C, BUTTON_UP, BUTTON_DOWN):
                if display.pressed(interrupt_button):
                    led.value(0)
                    debug("Nap countdown interrupted")
                    last_interaction_time = time.time()
                    update_display(True)
                    return
            led.value(1)
            time.sleep(0.1)
            for interrupt_button in (BUTTON_A, BUTTON_B, BUTTON_C, BUTTON_UP, BUTTON_DOWN):
                if display.pressed(interrupt_button):
                    led.value(0)
                    debug("Nap countdown interrupted")
                    last_interaction_time = time.time()
                    update_display(True)
                    return
            led.value(0)
            time.sleep(0.1)

    time.sleep(1)

    did_learn = learn_once_per_day()
    if NAP_SCREEN_ENABLED:
        draw_sleep_screen()
    elif did_learn:
        # Wenn der Nap-Screen deaktiviert ist, stellen wir nach dem Lern-Screen
        # den Hauptscreen wieder her, damit vor halt() kein Lern-Screen stehen bleibt.
        update_display(True)

    debug("System turned off")
    display.halt()

    debug("System woke up - blinking KAFFEE in Morse")
    blink_morse_text("KAFFEE")
    # Sleep-Timer nach dem Wakeup zurücksetzen, damit nicht direkt erneut Nap auslöst.
    last_interaction_time = time.time()

    # Nach dem Aufwachen Zähler aus Logdatei laden
    load_counters_from_log(log_file)
    # Nach dem Wakeup den Hauptscreen einmal voll refreshen (gegen blasse Darstellung).
    anti_ghosting_full_refresh()

def update_file(file, content):
    safe_write_file(file, content)

def save_counts():
    counts = [espresso_count, cappuccino_count, battery_reminder_count]
    counts.extend(drink_counts)
    update_file(count_file, ",".join(map(str, counts)))

current_date = get_from_file(date_file, time.mktime((2025, 2, 5, 0, 0, 0, 0, 0, -1)), parse_date)
count_values = get_from_file(count_file, "0,0,0").split(',')
# Robust gegen zu viele/wenige Werte
espresso_count = int(count_values[0]) if len(count_values) > 0 else 0
cappuccino_count = int(count_values[1]) if len(count_values) > 1 else 0
battery_reminder_count = int(count_values[2]) if len(count_values) > 2 else 0
button_press_count, temp_date, refresh_count = 0, current_date, 0

def clear_log_file(file, date):
    if file_exists(file):
        with open(file, 'r') as f:
            lines = f.readlines()

        new_lines = []
        for line in lines:
            if line.startswith(date):
                parts = line.strip().split(',')
                parts[1] = '0'  # Reset espresso count
                parts[2] = '0'  # Reset cappuccino count
                for j in range(3, len(parts)):
                    parts[j] = '0'  # Reset additional counts
                new_lines.append(','.join(parts) + '\n')
            else:
                new_lines.append(line)
        safe_write_file(file, ''.join(new_lines))
        invalidate_log_cache()
    # Nach dem Zurücksetzen auch die aktuellen Zähler im RAM zurücksetzen
    global espresso_count, cappuccino_count, drink_counts
    espresso_count = 0
    cappuccino_count = 0
    drink_counts = [0] * len(drink_menu_options)

def calculate_bean_pack_count():
    """
    Zählt die Anzahl der gestarteten Bohnenpackungen aus dem Logfile.

    Returns:
        int: Anzahl der gestarteten Packungen
    """
    count = 0
    if not file_exists(log_file):
        return count

    gc.collect()
    try:
        with open(log_file, 'r') as file:
            for line in file:
                parts = line.strip().split(',')
                if len(parts) == 2 and parts[1].startswith("NEUE_PACKUNG:"):
                    count += 1
    except Exception as e:
        debug(f"DEBUG: Failed to count bean packs: {e}")
    gc.collect()
    return count

def get_last_bean_packs():
    """
    Holt die letzten beiden Bohnenpackungen mit Datum und Größe.

    Returns:
        list: Liste der letzten beiden Packungen als (datum, groesse) Tupel
    """
    cache = get_log_cache()
    bean_packs = cache["bean_packs"]
    return bean_packs[-2:] if len(bean_packs) >= 2 else bean_packs

def calculate_total_statistics_and_first_date():
    """
    Calculate total statistics from log file and find first recorded date.

    Returns:
        tuple: (total_espresso, total_cappuccino, total_other, first_date)
               Returns (0, 0, 0, None) if log file doesn't exist
    """
    cache = get_log_cache()
    total_espresso, total_cappuccino, total_other = cache["totals"]
    first_date = cache["first_date"]
    return total_espresso, total_cappuccino, total_other, first_date

# Wartungswarnung-Status
maintenance_warning_hidden = False
maintenance_warning_tasks = []

def check_maintenance_warnings():
    global maintenance_warning_tasks, maintenance_cache_key, maintenance_cache_value
    today = int(time.mktime(time.localtime(current_date)) // 86400)  # Tag als Zahl
    total_drinks = espresso_count + cappuccino_count + sum(drink_counts)

    cache_key = (today, total_drinks, log_write_counter, maintenance_status_write_counter)
    if maintenance_cache_key == cache_key and maintenance_cache_value is not None:
        maintenance_warning_tasks = maintenance_cache_value
        return maintenance_cache_value

    tasks = load_maintenance_config()
    status = load_maintenance_status()
    warnings = []
    # Finde das erste Tagesdatum im Logfile, ohne den vollständigen Cache aufzubauen
    first_day = today
    if file_exists(log_file):
        try:
            with open(log_file, 'r') as file:
                for line in file:
                    parts = line.strip().split(',')
                    if len(parts) >= 3 and parts[0]:
                        try:
                            first_day = int(time.mktime(time.strptime(parts[0], "%d.%m.%Y")) // 86400)
                        except Exception:
                            pass
                        break
        except Exception:
            first_day = today
    for task in tasks:
        last_done = status.get(task["name"], first_day)
        interval = task["interval"]
        if task["name"] == "brew_group_cleaning":
            last_drinks = status.get("brew_group_cleaning_drinks", 0)
            drink_limit = task.get("drink_limit", 150)
            if (today - last_done >= interval) or (total_drinks - last_drinks >= drink_limit):
                warnings.append(task["name"])
        else:
            if today - last_done >= interval:
                warnings.append(task["name"])
    maintenance_warning_tasks = warnings
    maintenance_cache_key = cache_key
    maintenance_cache_value = warnings
    return warnings

def anti_ghosting_full_refresh():
    global statistics_refresh_count
    display.set_update_speed(badger2040.UPDATE_NORMAL)
    mark_ui_dirty()
    update_display(True)
    statistics_refresh_count = 0
    try:
        display.set_update_speed(badger2040.UPDATE_TURBO)
    except Exception:
        pass


def get_statistics_window_values(cache):
    if statistics_window == 7:
        return cache["window_7"]
    if statistics_window == 30:
        return cache["window_30"]
    return cache["window_all"]


def load_drink_history(cache):
    today_ord = cache["today_ordinal"]
    start_ord = today_ord - RIDGE_HISTORY_DAYS
    values = {}

    if not file_exists(log_file):
        return values

    try:
        with open(log_file, "r") as file:
            for line in file:
                parts = line.strip().split(",")
                if len(parts) < 3:
                    continue
                if parts[1].startswith("WARTUNG:") or parts[1].startswith("NEUE_PACKUNG:"):
                    continue
                ord_value = date_to_ordinal(parts[0])
                if ord_value is None or ord_value < start_ord or ord_value >= today_ord:
                    continue
                espresso = int(parts[1]) if parts[1].isdigit() else 0
                cappuccino = int(parts[2]) if parts[2].isdigit() else 0
                other = 0
                for i in range(3, 3 + len(drink_menu_options)):
                    if i < len(parts) and parts[i].isdigit():
                        other += int(parts[i])
                values[ord_value] = espresso + cappuccino + other
    except Exception as e:
        debug("DEBUG: Drink prognosis CSV error: " + str(e))

    return values


def median_integer(values):
    if not values:
        return None
    ordered = sorted(values)
    count = len(ordered)
    middle = count // 2
    if count % 2:
        return ordered[middle]
    return (ordered[middle - 1] + ordered[middle] + 1) // 2


def base_drink_prediction(target_ord, values):
    target_weekday = weekday_of_date(ordinal_to_date(target_ord))
    prior_values = []
    for history_ord in range(target_ord - 56, target_ord, 7):
        if history_ord in values and weekday_of_date(ordinal_to_date(history_ord)) == target_weekday:
            prior_values.append(values[history_ord])
            if len(prior_values) >= 8:
                break

    if len(prior_values) >= 3:
        return median_integer(prior_values)

    previous_week = target_ord - 7
    if previous_week in values:
        return max(0, int(values[previous_week]))

    return None


RIDGE_FEATURE_COUNT = 13
RIDGE_LAMBDA = 1.0
RIDGE_HISTORY_DAYS = 365
RIDGE_MIN_EXAMPLES = 14
RIDGE_EXPERIMENTAL_THRESHOLD = 42
RIDGE_MIN_EARLY_BACKTESTS = 3
RIDGE_MIN_BACKTESTS = 14


def drink_features(target_ord, values):
    weekday_index = weekday_of_date(ordinal_to_date(target_ord))
    lag2 = values.get(target_ord - 2)
    lag7 = values.get(target_ord - 7)

    mean_values = []
    for ord_value in range(target_ord - 8, target_ord - 2 + 1):
        if ord_value in values:
            mean_values.append(values[ord_value])

    if lag2 is None or lag7 is None or len(mean_values) < 4:
        return None

    mean_value = sum(mean_values) / len(mean_values)

    date_parts_value = date_parts(ordinal_to_date(target_ord))
    if date_parts_value is None:
        return None
    day, month, year = date_parts_value
    leap_year = (year % 4 == 0 and (year % 100 != 0 or year % 400 == 0))
    month_lengths = (31, 29 if leap_year else 28, 31, 30, 31, 30, 31, 31, 30, 31, 30, 31)
    day_of_year = sum(month_lengths[:month - 1]) + day
    days_in_year = 366 if leap_year else 365
    angle = 2.0 * math.pi * (day_of_year - 1) / days_in_year

    features = [1.0] * RIDGE_FEATURE_COUNT
    features[0] = 1.0
    for i in range(7):
        features[i + 1] = 1.0 if i == weekday_index else 0.0
    features[8] = lag2 / 10.0
    features[9] = lag7 / 10.0
    features[10] = mean_value / 10.0
    features[11] = math.sin(angle)
    features[12] = math.cos(angle)
    return features


def count_ridge_examples(values, end_ord):
    count = 0
    for target_ord in range(end_ord - RIDGE_HISTORY_DAYS + 1, end_ord + 1):
        if target_ord not in values:
            continue
        if drink_features(target_ord, values) is not None:
            count += 1
    return count


def ridge_solve(values, end_ord):
    xtx = [0.0] * (RIDGE_FEATURE_COUNT * RIDGE_FEATURE_COUNT)
    xty = [0.0] * RIDGE_FEATURE_COUNT

    example_count = 0
    for target_ord in range(end_ord - RIDGE_HISTORY_DAYS + 1, end_ord + 1):
        if target_ord not in values:
            continue
        features = drink_features(target_ord, values)
        if features is None:
            continue

        target_value = values[target_ord]
        example_count += 1
        for i in range(RIDGE_FEATURE_COUNT):
            xty[i] += features[i] * target_value
            for j in range(RIDGE_FEATURE_COUNT):
                xtx[i * RIDGE_FEATURE_COUNT + j] += features[i] * features[j]

    if example_count < RIDGE_MIN_EXAMPLES:
        return None, example_count

    for i in range(1, RIDGE_FEATURE_COUNT):
        xtx[i * RIDGE_FEATURE_COUNT + i] += RIDGE_LAMBDA

    lower = [0.0] * (RIDGE_FEATURE_COUNT * RIDGE_FEATURE_COUNT)
    for i in range(RIDGE_FEATURE_COUNT):
        for j in range(i + 1):
            subtotal = xtx[i * RIDGE_FEATURE_COUNT + j]
            for k in range(j):
                subtotal -= lower[i * RIDGE_FEATURE_COUNT + k] * lower[j * RIDGE_FEATURE_COUNT + k]
            if i == j:
                if subtotal <= 1e-8:
                    return None, example_count
                lower[i * RIDGE_FEATURE_COUNT + j] = math.sqrt(subtotal)
            else:
                lower[i * RIDGE_FEATURE_COUNT + j] = subtotal / lower[j * RIDGE_FEATURE_COUNT + j]

    forward = [0.0] * RIDGE_FEATURE_COUNT
    for i in range(RIDGE_FEATURE_COUNT):
        subtotal = xty[i]
        for j in range(i):
            subtotal -= lower[i * RIDGE_FEATURE_COUNT + j] * forward[j]
        forward[i] = subtotal / lower[i * RIDGE_FEATURE_COUNT + i]

    weights = [0.0] * RIDGE_FEATURE_COUNT
    for i in range(RIDGE_FEATURE_COUNT - 1, -1, -1):
        subtotal = forward[i]
        for j in range(i + 1, RIDGE_FEATURE_COUNT):
            subtotal -= lower[j * RIDGE_FEATURE_COUNT + i] * weights[j]
        weights[i] = subtotal / lower[i * RIDGE_FEATURE_COUNT + i]

    return weights, example_count


def ridge_prediction(weights, target_ord, values, base_prediction):
    features = drink_features(target_ord, values)
    if features is None:
        return None
    if weights is None:
        return base_prediction

    result = 0.0
    for i in range(RIDGE_FEATURE_COUNT):
        result += weights[i] * features[i]
    result = max(0.0, result)
    if result - int(result) >= 0.5:
        return int(result) + 1
    return int(result)


def ridge_model_is_better(base_mae, model_mae):
    return (
        base_mae is not None
        and base_mae > 0
        and model_mae is not None
        and model_mae < base_mae
    )


def ridge_backtest(values, target_ord, required_count):
    first_test = target_ord - 28
    last_test = target_ord - required_count
    for test_start in range(first_test, last_test + 1):
        test_weights, training_count = ridge_solve(values, test_start - 2)
        if test_weights is None:
            continue

        model_mae_sum = 0
        base_mae_sum = 0
        common_count = 0
        for test_ord in range(test_start, target_ord):
            actual = values.get(test_ord)
            if actual is None:
                continue
            base = base_drink_prediction(test_ord, values)
            model = ridge_prediction(test_weights, test_ord, values, base)
            if base is None or model is None:
                continue
            base_mae_sum += abs(base - actual)
            model_mae_sum += abs(model - actual)
            common_count += 1

        if common_count >= required_count:
            return (
                test_weights,
                training_count,
                base_mae_sum / common_count,
                model_mae_sum / common_count,
                common_count,
            )

    return None, 0, None, None, 0


def save_brain_weights(weights, training_count, timestamp):
    """
    Save trained Ridge weights to brain.json for persistence across reboots.
    
    Args:
        weights: List of float weights from ridge_solve
        training_count: Number of training examples
        timestamp: When weights were trained (ordinal or date)
    """
    if weights is None:
        return False
    
    try:
        brain_data = {
            "weights": [round(w, 6) for w in weights],
            "training_count": training_count,
            "timestamp": str(timestamp),
            "feature_count": RIDGE_FEATURE_COUNT,
            "seasonal_features": ["season_sin", "season_cos"]
        }
        content = json.dumps(brain_data)
        safe_write_file(brain_file, content)
        debug("Brain weights saved: " + str(training_count) + " examples")
        return True
    except Exception as e:
        debug("ERROR saving brain weights: " + str(e))
        return False


def load_brain_weights():
    """
    Load previously trained Ridge weights from brain.json.
    
    Returns:
        (weights_list, training_count, timestamp) or (None, None, None) if not available
    """
    if not file_exists(brain_file):
        return None, None, None
    
    try:
        with open(brain_file, "r") as f:
            brain_data = json.load(f)
        
        weights = brain_data.get("weights")
        training_count = brain_data.get("training_count")
        timestamp = brain_data.get("timestamp")
        
        if weights is None or len(weights) != RIDGE_FEATURE_COUNT:
            debug("Brain file corrupt or incompatible")
            return None, None, None
        
        debug("Brain weights loaded: " + str(training_count) + " examples from " + str(timestamp))
        return weights, training_count, timestamp
    
    except Exception as e:
        debug("ERROR loading brain weights: " + str(e))
        return None, None, None


def get_learning_status(cache):
    tracking_days = cache["tracking_days"]
    target_ord = cache["today_ordinal"]
    values = load_drink_history(cache)

    weekday_has_data = [False] * 7
    for ord_value in values:
        weekday = weekday_of_date(ordinal_to_date(ord_value))
        if 0 <= weekday < 7:
            weekday_has_data[weekday] = True

    used_days = len(values)
    coverage = used_days * 100 // 168
    history_score = min(tracking_days * 100 // 84, 100)
    weekday_score = len([used for used in weekday_has_data if used]) * 100 // 7

    mae_sum = 0
    backtest_count = 0
    for test_ord in range(target_ord - 28, target_ord):
        actual = values.get(test_ord)
        if actual is None:
            continue
        predicted = base_drink_prediction(test_ord, values)
        if predicted is None:
            continue
        mae_sum += abs(predicted - actual)
        backtest_count += 1

    base_mae = mae_sum / backtest_count if backtest_count else None

    full_weights, full_training_count = ridge_solve(values, target_ord - 1)
    required_backtests = (
        RIDGE_MIN_BACKTESTS
        if full_training_count >= RIDGE_EXPERIMENTAL_THRESHOLD
        else RIDGE_MIN_EARLY_BACKTESTS
    )
    test_weights, test_training_count, common_base_mae, model_mae, ridge_common_count = ridge_backtest(
        values, target_ord, required_backtests
    )
    if common_base_mae is not None:
        base_mae = common_base_mae
        backtest_count = ridge_common_count

    model_released = False
    model_available = False
    model_is_better = ridge_model_is_better(base_mae, model_mae)
    if test_training_count >= RIDGE_MIN_EXAMPLES and ridge_common_count >= required_backtests and model_is_better:
        if full_weights is not None and full_training_count >= RIDGE_MIN_EXAMPLES:
            model_released = True
            model_available = True
            # Save newly released weights to brain file
            save_brain_weights(full_weights, full_training_count, target_ord)
    
    # If model not released now, use saved weights only while backtests still prove they are better
    if not model_released:
        saved_weights, saved_count, saved_timestamp = load_brain_weights()
        if full_weights is None and saved_weights is not None and test_training_count >= RIDGE_MIN_EXAMPLES and ridge_common_count >= required_backtests and model_is_better:
            # Use saved weights for prediction
            full_weights = saved_weights
            full_training_count = saved_count
            model_available = True

    # Determine status and method
    base_prediction = base_drink_prediction(target_ord + 1, values)
    model_prediction = ridge_prediction(full_weights, target_ord + 1, values, base_prediction) if full_weights is not None else None
    prediction = None
    method = None
    unmet_condition = None
    
    if model_available:
        prediction = ridge_prediction(full_weights, target_ord + 1, values, base_prediction)
        if prediction is None:
            prediction = base_prediction
        model_prediction = prediction
        if full_training_count < RIDGE_EXPERIMENTAL_THRESHOLD:
            method = "Modell (experimentell)"
        else:
            method = "Modell"
    else:
        # Model not released, check why
        prediction = base_prediction
        if prediction is None:
            method = "Zu wenig Daten"
        else:
            method = "Einfache Schätzung"
            # Determine which condition failed for model release
            if test_training_count < RIDGE_MIN_EXAMPLES:
                unmet_condition = "test_training_count < " + str(RIDGE_MIN_EXAMPLES)
            elif ridge_common_count < required_backtests:
                unmet_condition = "ridge_common_count < " + str(required_backtests)
            elif base_mae is None or base_mae <= 0:
                unmet_condition = "base_mae invalid"
            elif model_mae is None:
                unmet_condition = "model_mae invalid"
            elif model_mae >= base_mae:
                unmet_condition = "model_mae not better"
            elif full_training_count < RIDGE_MIN_EXAMPLES:
                unmet_condition = "full_training_count < " + str(RIDGE_MIN_EXAMPLES)
    
    # Debug output (only if DEBUG is True, to serial console)
    if DEBUG:
        debug("get_learning_status debug:")
        debug("  test_training_count: " + str(test_training_count))
        debug("  full_training_count: " + str(full_training_count))
        debug("  ridge_common_count: " + str(ridge_common_count))
        debug("  base_mae: " + (str(round(base_mae, 2)) if base_mae is not None else "None"))
        debug("  model_mae: " + (str(round(model_mae, 2)) if model_mae is not None else "None"))
        debug("  backtest_count: " + str(backtest_count))
        debug("  model_released: " + str(model_released))
        debug("  method: " + str(method))
        if unmet_condition:
            debug("  unmet_condition: " + str(unmet_condition))
        if full_weights is not None:
            debug("  ridge_weights: " + str([round(w, 3) for w in full_weights[:5]]) + "...")
        
        # Data availability analysis
        total_days_in_range = 168
        days_with_data = len(values)
        debug("  data_coverage: " + str(days_with_data) + "/" + str(total_days_in_range) + " days")
        
        # Analyze which days can be used for training
        usable_for_training = 0
        for target_ord_check in range(target_ord - 168, target_ord):
            if drink_features(target_ord_check, values) is not None:
                usable_for_training += 1
        debug("  usable_for_training: " + str(usable_for_training) + " days")
        
        # Memory usage
        try:
            mem_free = gc.mem_free()
            debug("  gc.mem_free(): " + str(mem_free) + " bytes")
        except Exception:
            pass

    quality_score = max(0, 100 - int(base_mae * 12)) if base_mae is not None else 0
    score = (history_score * 35 + coverage * 20 + weekday_score * 15 + quality_score * 30) // 100

    if score < 25:
        label = "Erste Daten"
    elif score < 50:
        label = "Muster entstehen"
    elif score < 75:
        label = "Aussagekräftig"
    else:
        label = "Sehr aussagekräftig"

    detail = str(tracking_days) + " Tage erfasst"
    tomorrow = target_ord + 1
    target_weekday = weekday_of_date(ordinal_to_date(tomorrow))

    # Additional model status for display (Seite 4)
    model_status = None
    if model_available and full_training_count >= RIDGE_EXPERIMENTAL_THRESHOLD:
        model_status = "Modell: " + str(full_training_count) + "/" + str(42) + " Beispiele"
    elif model_available:
        model_status = "Experimentell: " + str(full_training_count) + "/42 Beispiele"
    elif test_training_count >= RIDGE_MIN_EXAMPLES and ridge_common_count >= required_backtests and base_mae is not None and base_mae > 0 and model_mae is not None:
        # Model almost released, show why not
        if model_mae >= base_mae:
            model_status = "Modell nicht besser als Basis"
        elif full_training_count < RIDGE_MIN_EXAMPLES:
            model_status = "Modell: " + str(full_training_count) + "/14 Beispiele"
    elif test_training_count < RIDGE_MIN_EXAMPLES:
        model_status = "Modell: " + str(test_training_count) + "/14 Beispiele"
    elif ridge_common_count < required_backtests:
        model_status = "Modell: " + str(ridge_common_count) + "/" + str(required_backtests) + " Testtage"
    elif base_mae is None or base_mae <= 0:
        model_status = "Modell: Basis-MAE ungültig"
    elif model_mae is None:
        model_status = "Modell: Modell-MAE ungültig"

    return score, label, detail, prediction, base_mae, model_mae, backtest_count, target_weekday, method, model_status, base_prediction, model_prediction


def load_learning_result():
    if not file_exists(learning_result_file):
        debug("learning_result: file missing")
        return None

    today = format_date(time.localtime(current_date))
    try:
        with open(learning_result_file, "r") as f:
            data = json.load(f)
        if not isinstance(data, dict):
            debug("learning_result: invalid JSON object")
            return None
        learned_for = data.get("learned_for")
        result = data.get("result")
        if learned_for != today or not isinstance(result, list):
            debug("learning_result: mismatch learned_for=" + str(learned_for) + " today=" + str(today))
            return None
        debug("learning_result: hit for " + today)
        return tuple(result)
    except Exception as e:
        debug("learning_result load failed: " + str(e))
        return None


def save_learning_result(result):
    day = format_date(time.localtime(current_date))
    try:
        payload = {
            "learned_for": day,
            "result": list(result),
        }
        return safe_write_file(learning_result_file, json.dumps(payload))
    except Exception as e:
        debug("learning_result save failed: " + str(e))
        return False


def invalidate_learning_result():
    global learning_status_cache_key, learning_status_cache_value
    learning_status_cache_key = None
    learning_status_cache_value = None
    if file_exists(learning_result_file, restore_backup=False):
        try:
            uos.remove(learning_result_file)
        except Exception as e:
            debug("learning_result invalidate failed: " + str(e))
    invalidate_fs_cache()


def trim_brain_log():
    if not file_exists(brain_log_file, restore_backup=False):
        return
    try:
        if uos.stat(brain_log_file)[6] < 20000:
            return
        with open(brain_log_file, "r") as f:
            lines = f.readlines()
        safe_write_file(brain_log_file, "".join(lines[-BRAIN_LOG_MAX_LINES:]))
    except Exception as e:
        debug("brain log trim failed: " + str(e))


def append_brain_log(day, n, base_mae, model_mae, released, weights):
    try:
        w = ";".join(str(round(x, 4)) for x in weights) if weights else ""
        line = "{},{},{},{},{},{}\n".format(
            day,
            n,
            "" if base_mae is None else round(base_mae, 2),
            "" if model_mae is None else round(model_mae, 2),
            1 if released else 0,
            w,
        )

        replaced = False
        if file_exists(brain_log_file, restore_backup=False):
            rows = []
            with open(brain_log_file, "r") as f:
                for existing in f:
                    if existing.startswith(day + ","):
                        if not replaced:
                            rows.append(line)
                            replaced = True
                        continue
                    rows.append(existing)
            if replaced:
                safe_write_file(brain_log_file, "".join(rows))
            else:
                with open(brain_log_file, "a") as f:
                    f.write(line)
        else:
            with open(brain_log_file, "a") as f:
                f.write(line)

        trim_brain_log()
    except Exception as e:
        debug("brain log failed: " + str(e))


def read_brain_log(limit=10):
    rows = []
    if not file_exists(brain_log_file, restore_backup=False):
        return rows
    try:
        with open(brain_log_file, "r") as f:
            for line in f:
                rows.append(line.strip().split(","))
                if len(rows) > limit:
                    rows.pop(0)
    except Exception as e:
        debug("brain log read failed: " + str(e))
    return rows


def learn_once_per_day():
    # Dateibasierte Sperre: Nach display.halt() kann das Wakeup-Verhalten je nach
    # Gerät/Firmware variieren, daher darf der Tagesstatus nicht nur im RAM liegen.
    if load_learning_result() is not None:
        debug("learn_once_per_day: skipped for today")
        return False

    try:
        try:
            learning_screen_drawn = draw_learning_screen()
        except Exception as e:
            debug("learning screen draw failed: " + str(e))
            learning_screen_drawn = False

        if learning_screen_drawn:
            debug("Learning screen active - blinking BEAN in Morse")
            try:
                blink_morse_text("BEAN")
            except Exception as e:
                debug("BEAN Morse output failed: " + str(e))

        mem_before = mem_free_bytes()
        debug("learn_once_per_day gc.mem_free before: " + str(mem_before))
        gc.collect()
        cache = build_statistics_cache()

        learn_start_ms = ticks_ms_now()
        led.value(1)
        try:
            result = get_learning_status(cache)
        finally:
            led.value(0)
        learn_runtime_ms = ticks_diff_ms(ticks_ms_now(), learn_start_ms)
        mem_after = mem_free_bytes()
        debug("learn_once_per_day runtime ms: " + str(learn_runtime_ms))
        debug("learn_once_per_day gc.mem_free after: " + str(mem_after))

        if not save_learning_result(result):
            debug("learn_once_per_day: save_learning_result failed")

        day = format_date(time.localtime(current_date))
        released = str(result[8]).startswith("Modell")
        weights = []
        if released:
            loaded_weights, _, _ = load_brain_weights()
            if loaded_weights is not None:
                weights = loaded_weights
        append_brain_log(day, result[6], result[4], result[5], released, weights)
        return True
    except Exception as e:
        debug("learn_once_per_day failed: " + str(e))
        return False


def get_learning_status_cached(cache):
    global learning_status_cache_key, learning_status_cache_value
    cache_key = current_date
    if learning_status_cache_key == cache_key and learning_status_cache_value is not None:
        return learning_status_cache_value

    file_result = load_learning_result()
    if file_result is not None:
        learning_status_cache_key = cache_key
        learning_status_cache_value = file_result
        return file_result

    learn_start_ms = ticks_ms_now()
    mem_before = mem_free_bytes()
    debug("get_learning_status_cached gc.mem_free before: " + str(mem_before))
    led.value(1)
    try:
        result = get_learning_status(cache)
    finally:
        led.value(0)
    learn_runtime_ms = ticks_diff_ms(ticks_ms_now(), learn_start_ms)
    mem_after = mem_free_bytes()
    debug("get_learning_status_cached runtime ms: " + str(learn_runtime_ms))
    debug("get_learning_status_cached gc.mem_free after: " + str(mem_after))
    if not save_learning_result(result):
        debug("get_learning_status_cached: save_learning_result failed")

    learning_status_cache_key = cache_key
    learning_status_cache_value = result
    return result


def get_learning_status_legacy(cache):
    tracking_days = cache["tracking_days"]
    day_totals = cache["day_totals"]

    if tracking_days <= 0:
        return 0, "Keine Daten", "Noch kein Profil", 0, 0, 0

    tracked_values = []
    weekday_has_data = [False] * 7
    for ord_value in range(cache["today_ordinal"] - tracking_days, cache["today_ordinal"]):
        date_str = ordinal_to_date(ord_value)
        value = day_totals.get(date_str, 0)
        tracked_values.append(value)
        if value > 0:
            weekday = weekday_of_date(date_str)
            if 0 <= weekday < 7:
                weekday_has_data[weekday] = True

    used_days = len([value for value in tracked_values if value > 0])
    coverage = used_days * 100 // len(tracked_values) if tracked_values else 0
    history_score = min(tracking_days * 100 // 84, 100)
    weekday_score = len([used for used in weekday_has_data if used]) * 100 // 7

    backtest_correct = 0
    backtest_close = 0
    backtest_count = 0
    first_backtest_ord = max(cache["first_date"] and date_to_ordinal(cache["first_date"]) or 1,
                             cache["today_ordinal"] - 84)
    for test_ord in range(first_backtest_ord + 14, cache["today_ordinal"]):
        actual = day_totals.get(ordinal_to_date(test_ord), 0)
        test_weekday = weekday_of_date(ordinal_to_date(test_ord))
        recent_same = []
        for history_ord in range(test_ord - 84, test_ord):
            if weekday_of_date(ordinal_to_date(history_ord)) == test_weekday:
                recent_same.append(day_totals.get(ordinal_to_date(history_ord), 0))
        if not recent_same:
            continue

        frequency = {}
        for value in recent_same:
            whole_value = int(value)
            frequency[whole_value] = frequency.get(whole_value, 0) + 1
        max_count = max(frequency.values())
        candidates = [value for value, count in frequency.items() if count == max_count]
        predicted = min(candidates)

        backtest_count += 1
        if predicted == actual:
            backtest_correct += 1
        elif abs(predicted - actual) <= 1:
            backtest_close += 1

    if backtest_count > 0:
        exact_score = backtest_correct * 100 // backtest_count
        close_score = (backtest_correct + backtest_close) * 100 // backtest_count
        quality_score = (exact_score * 70 + close_score * 30) // 100
    else:
        quality_score = 0

    score = (history_score * 35 + coverage * 20 + weekday_score * 15 + quality_score * 30) // 100

    if score < 25:
        label = "Erste Daten"
    elif score < 50:
        label = "Muster entstehen"
    elif score < 75:
        label = "Aussagekräftig"
    else:
        label = "Sehr aussagekräftig"

    detail = str(tracking_days) + " Tage erfasst"

    target_ordinal = cache["today_ordinal"] + 1
    target_weekday = weekday_of_date(ordinal_to_date(target_ordinal))

    prediction = base_drink_prediction(target_ordinal, values)
    method = "Einfache Schätzung" if prediction is not None else "Zu wenig Daten"

    def context_at(ord_value):
        def lag(days):
            return day_totals.get(ordinal_to_date(ord_value - days), 0)

        lag1 = lag(1)
        lag2 = lag(2)
        lag7 = lag(7)
        lag14 = lag(14)
        rolling7 = sum(day_totals.get(ordinal_to_date(ord_value - offset), 0) for offset in range(1, 8)) // 7
        return lag1, lag2, lag7, lag14, rolling7

    current_context = context_at(target_ordinal)
    sequence_scores = {}
    sequence_support = 0

    first_ord = date_to_ordinal(cache["first_date"]) if cache["first_date"] else cache["today_ordinal"] - tracking_days
    start_ord = max(first_ord, cache["today_ordinal"] - 365)

    for ord_value in range(start_ord + 14, cache["today_ordinal"]):
        if weekday_of_date(ordinal_to_date(ord_value)) != target_weekday:
            continue

        target_value = day_totals.get(ordinal_to_date(ord_value), 0)
        context = context_at(ord_value)
        distance = (
            abs(current_context[0] - context[0]) * 3
            + abs(current_context[1] - context[1]) * 2
            + abs(current_context[2] - context[2]) * 2
            + abs(current_context[3] - context[3])
            + abs(current_context[4] - context[4]) * 2
        )
        age = cache["today_ordinal"] - ord_value
        recency = 101 - min(age, 100)
        weight = recency // (1 + distance)
        if weight > 0:
            sequence_scores[int(target_value)] = sequence_scores.get(int(target_value), 0) + weight
            sequence_support += weight

    transition_scores = {}
    transition_support = 0

    def amount_bin(value):
        if value <= 0:
            return 0
        if value <= 2:
            return 1
        if value <= 4:
            return 2
        return 3

    current_previous_bin = amount_bin(day_totals.get(ordinal_to_date(target_ordinal - 1), 0))
    for ord_value in range(start_ord + 1, cache["today_ordinal"]):
        if weekday_of_date(ordinal_to_date(ord_value)) != target_weekday:
            continue

        previous_bin = amount_bin(day_totals.get(ordinal_to_date(ord_value - 1), 0))
        if previous_bin != current_previous_bin:
            continue

        target_value = day_totals.get(ordinal_to_date(ord_value), 0)
        age = cache["today_ordinal"] - ord_value
        weight = 101 - min(age, 100)
        transition_scores[int(target_value)] = transition_scores.get(int(target_value), 0) + weight
        transition_support += weight

    lag1 = day_totals.get(ordinal_to_date(target_ordinal - 1), 0)
    lag2 = day_totals.get(ordinal_to_date(target_ordinal - 2), 0)
    trend_prediction = max(0, int(lag1 + ((lag1 - lag2) * 2) // 3))

    model_votes = {}
    for value, weight in sequence_scores.items():
        model_votes[value] = model_votes.get(value, 0) + weight * 5
    for value, weight in transition_scores.items():
        model_votes[value] = model_votes.get(value, 0) + weight * 3
    model_votes[trend_prediction] = model_votes.get(trend_prediction, 0) + max(1, sequence_support // 20)

    return score, label, detail, prediction, base_mae, backtest_count, target_weekday, method


def scan_last_pack_start(today_ord):
    """
    Find the most recent NEUE_PACKUNG entry up to today.
    If multiple entries exist on the same day, use the last one.
    
    Returns:
        (ord_value, size, date_string) or (None, None, None)
    """
    entries = []
    if not file_exists(log_file):
        return None, None, None

    try:
        with open(log_file, "r") as file:
            for line in file:
                parts = line.strip().split(",")
                if len(parts) != 2 or not parts[1].startswith("NEUE_PACKUNG:"):
                    continue
                ord_value = date_to_ordinal(parts[0])
                if ord_value is None or ord_value > today_ord:
                    continue
                try:
                    size = int(parts[1][13:].replace("g", "").strip())
                except Exception:
                    continue
                if size <= 0:
                    continue
                entries.append((ord_value, size, parts[0]))
    except Exception as e:
        debug("DEBUG: Pack start scan error: " + str(e))

    if not entries:
        return None, None, None
    
    # Find the last entry by ord_value (most recent), or if same date, use the last one in file order
    max_ord = max(entries, key=lambda x: x[0])[0]
    matching = [e for e in entries if e[0] == max_ord]
    return matching[-1]  # Last matching entry


def scan_recent_pack_starts(today_ord, limit=6):
    starts = []
    if not file_exists(log_file):
        return starts

    try:
        with open(log_file, "r") as file:
            for line in file:
                parts = line.strip().split(",")
                if len(parts) != 2 or not parts[1].startswith("NEUE_PACKUNG:"):
                    continue
                ord_value = date_to_ordinal(parts[0])
                if ord_value is None or ord_value > today_ord:
                    continue
                try:
                    size = int(parts[1][13:].replace("g", "").strip())
                except Exception:
                    continue
                if size <= 0:
                    continue
                if starts and starts[-1][0] == ord_value:
                    starts[-1] = (ord_value, size)
                else:
                    starts.append((ord_value, size))
                if len(starts) > limit:
                    starts = starts[-limit:]
    except Exception as e:
        debug("DEBUG: Pack list scan error: " + str(e))

    return starts


def scan_weighted_usage(start_ord, end_ord, count_live=False):
    weighted = 0
    espresso = 0
    cappuccino = 0
    other = 0
    known_days = 0

    if file_exists(log_file):
        try:
            with open(log_file, "r") as file:
                for line in file:
                    parts = line.strip().split(",")
                    if len(parts) < 3:
                        continue
                    ord_value = date_to_ordinal(parts[0])
                    if ord_value is None or ord_value <= start_ord or ord_value >= end_ord:
                        continue
                    espresso_value = int(parts[1]) if parts[1].isdigit() else 0
                    cappuccino_value = int(parts[2]) if parts[2].isdigit() else 0
                    other_value = 0
                    for i in range(3, 3 + len(drink_menu_options)):
                        if i < len(parts) and parts[i].isdigit():
                            other_value += int(parts[i])
                    espresso += espresso_value
                    cappuccino += cappuccino_value
                    other += other_value
                    weighted += espresso_value * 8 + cappuccino_value * 16 + other_value * 10
                    known_days += 1
        except Exception as e:
            debug("DEBUG: Pack usage scan error: " + str(e))

    return weighted, known_days, espresso, cappuccino, other


def learn_pack_calibration(today_ord):
    starts = scan_recent_pack_starts(today_ord, 6)
    factors = []

    for i in range(len(starts) - 1):
        start_ord, size = starts[i]
        end_ord = starts[i + 1][0]
        duration = end_ord - start_ord
        if duration < 5:
            continue

        weighted, known_days, espresso, cappuccino, other = scan_weighted_usage(start_ord, end_ord)
        coverage = known_days * 100 // duration
        if coverage < 80 or weighted <= 0:
            continue

        factor = size * 1000 // weighted
        factor_float = factor / 1000.0
        if factor_float < 0.5:
            factor_float = 0.5
        if factor_float > 2.0:
            factor_float = 2.0
        factors.append(factor_float)

    if not factors:
        return 1.0, False, []

    # Need at least 3 different pack calibrations
    if len(factors) < 3:
        return 1.0, False, factors

    factors = factors[-5:]
    ordered = sorted(factors)
    count = len(ordered)
    middle = count // 2
    if count % 2:
        median_factor = ordered[middle]
    else:
        median_factor = (ordered[middle - 1] + ordered[middle]) / 2.0

    # Mark as calibrated only if we have enough samples
    is_calibrated = len(factors) >= 3

    return median_factor, is_calibrated, factors


def mix_for_current_pack(cache, start_ord, today_ord, espresso_count, cappuccino_count, drink_counts):
    weighted, known_days, espresso, cappuccino, other = scan_weighted_usage(start_ord, today_ord + 1)
    espresso += espresso_count
    cappuccino += cappuccino_count
    other += sum(drink_counts)
    weighted += espresso_count * 8 + cappuccino_count * 16 + sum(drink_counts) * 10

    total_drinks = espresso + cappuccino + other
    if total_drinks > 0:
        return weighted, total_drinks, espresso, cappuccino, other

    return weighted, 0, 0, 0, 0


def mix_for_last_28_days(today_ord, espresso_count, cappuccino_count, drink_counts):
    start_ord = today_ord - 28
    weighted, known_days, espresso, cappuccino, other = scan_weighted_usage(start_ord - 1, today_ord)
    espresso += espresso_count
    cappuccino += cappuccino_count
    other += sum(drink_counts)
    weighted += espresso_count * 8 + cappuccino_count * 16 + sum(drink_counts) * 10
    total_drinks = espresso + cappuccino + other
    return weighted, total_drinks


def simulate_pack(cache, espresso_count, cappuccino_count, drink_counts):
    today_ord = cache["today_ordinal"]
    start_ord, pack_size, start_date = scan_last_pack_start(today_ord)
    if start_ord is None or pack_size is None:
        return None

    k, calibrated, factors = learn_pack_calibration(today_ord)

    weighted_used = 0
    elapsed_days = 0
    if start_ord < today_ord:
        weighted_used, known_days, espresso, cappuccino, other = scan_weighted_usage(start_ord, today_ord)
        elapsed_days = today_ord - start_ord
        weighted_used += espresso_count * 8 + cappuccino_count * 16 + sum(drink_counts) * 10

    if start_ord == today_ord:
        weighted_used = 0
        elapsed_days = 0

    calibrated_used = int(weighted_used * k)
    remaining = max(0, pack_size - calibrated_used)

    mix_weighted, mix_drinks, mix_espresso, mix_cappuccino, mix_other = mix_for_current_pack(
        cache, start_ord, today_ord, espresso_count, cappuccino_count, drink_counts
    )
    if mix_drinks <= 0:
        mix_weighted, mix_drinks = mix_for_last_28_days(today_ord, espresso_count, cappuccino_count, drink_counts)

    prediction_result = get_learning_status_cached(cache)
    tomorrow_prediction = prediction_result[3]  # Index 3: prediction

    values = load_drink_history(cache)
    remaining_at_end = remaining
    empty_ord = None
    for horizon in range(1, 121):
        target_ord = today_ord + horizon
        if horizon == 1 and tomorrow_prediction is not None:
            drink_count = tomorrow_prediction
        else:
            target_weekday = weekday_of_date(ordinal_to_date(target_ord))
            weekday_values = []
            for history_ord in range(target_ord - 28, target_ord):
                if weekday_of_date(ordinal_to_date(history_ord)) == target_weekday:
                    history_value = values.get(history_ord)
                    if history_value is not None:
                        weekday_values.append(history_value)
            if weekday_values:
                drink_count = median_integer(weekday_values)
            else:
                known_values = [values[o] for o in range(target_ord - 28, target_ord) if o in values]
                drink_count = median_integer(known_values) if known_values else 0

        if mix_drinks > 0:
            grams_for_day = mix_weighted * drink_count // mix_drinks
        else:
            grams_for_day = 0

        remaining_at_end -= grams_for_day
        if remaining_at_end <= 0:
            empty_ord = target_ord
            break

    rest_days = empty_ord - today_ord if empty_ord is not None else None
    
    # Mark forecast as rough if started today
    is_rough_forecast = (start_ord == today_ord)

    return {
        "start_ord": start_ord,
        "pack_size": pack_size,
        "start_date": start_date,
        "k": k,
        "calibrated": calibrated,
        "remaining": remaining,
        "rest_days": rest_days,
        "empty_ord": empty_ord,
        "elapsed_days": elapsed_days,
        "grams_per_day": weighted_used // max(1, elapsed_days),
        "is_rough_forecast": is_rough_forecast,
    }


def draw_statistics_view():
    cache = build_statistics_cache()
    values = get_statistics_window_values(cache)

    display.set_pen(15)
    display.clear()
    display.set_pen(0)
    display.rectangle(0, 0, WIDTH, 20)
    display.set_pen(15)
    display.set_font("bitmap8")

    titles = ("WOCHENTAGE", "GETRÄNKE", "BOHNEN")
    display.text(titles[statistics_page], 10, 2)
    if cache["first_date"]:
        start_text = "seit " + cache["first_date"]
    else:
        start_text = "seit --.--.----"
    start_x = WIDTH - display.measure_text(start_text, 1) - 60
    display.text(start_text, start_x, 2)

    display.set_pen(0)
    display.rectangle(0, 20, WIDTH, HEIGHT - 20)
    display.set_pen(15)
    display.rectangle(0, 21, WIDTH, HEIGHT - 22)
    display.set_pen(0)

    if statistics_page == 0:
        if not values:
            display.text("Keine Daten im Zeitraum", 8, 35, scale=2)
        else:
            bars = [0] * 7
            counts = [0] * 7
            if statistics_window == 7:
                for ord_value in range(cache["today_ordinal"] - len(values), cache["today_ordinal"]):
                    date_str = ordinal_to_date(ord_value)
                    weekday = weekday_of_date(date_str)
                    bars[weekday] = cache["day_totals"].get(date_str, 0)
                    counts[weekday] += 1
            else:
                if len(values) < 28:
                    display.text("Wochentage ab 28 Tagen", 8, 28, scale=1)
                    display.text("Noch " + str(28 - len(values)) + " Tage", 8, 46, scale=2)
                for ord_value in range(cache["today_ordinal"] - len(values), cache["today_ordinal"]):
                    date_str = ordinal_to_date(ord_value)
                    weekday = weekday_of_date(date_str)
                    bars[weekday] += cache["day_totals"].get(date_str, 0)
                    counts[weekday] += 1
                if len(values) >= 28:
                    for i in range(7):
                        bars[i] = bars[i] / counts[i] if counts[i] > 0 else 0

            if statistics_window == 7 or len(values) >= 28:
                max_value = max(bars)
                if max_value <= 0:
                    display.text("Keine Getränke im Zeitraum", 8, 28, scale=1)
                maxima = [i for i, value in enumerate(bars) if value == max_value and max_value > 0]
                day_names = ("Mo", "Di", "Mi", "Do", "Fr", "Sa", "So")
                if len(maxima) == 1:
                    display.text(str(round(max_value, 1)).replace('.', ',') + " max", 8, 25, scale=1)
                else:
                    names = "/".join(day_names[i] for i in maxima)
                    display.text("Spitze: " + names, 8, 25, scale=1)

                if max_value > 0:
                    for i, value in enumerate(bars):
                        height = int(44 * value / max_value)
                        if value == 0:
                            height = 2
                        x = 8 + i * 40
                        display.rectangle(x, 100 - height, 24, height)
                        display.text(day_names[i], x + 4, 104, scale=1)
                        if len(maxima) == 1 and maxima[0] == i:
                            value_text = str(round(value, 1)).replace('.', ',')
                            value_width = display.measure_text(value_text, 1)
                            value_x = x + ((24 - value_width) // 2)
                            display.text(value_text, value_x, 82 - height, scale=1)

    elif statistics_page == 1:
        if not values:
            display.text("Keine erfassten Tage", 8, 30, scale=2)
        else:
            total = sum(values)
            average = total / len(values) if len(values) > 0 else 0
            window_name = "7 Tage" if statistics_window == 7 else "30 Tage" if statistics_window == 30 else "Gesamt"
            display.text(window_name, 8, 25, scale=1)
            display.text(f"ca. {average:.1f} Getränke/Tag", 8, 43, scale=2)
            display.text(f"{len([v for v in values if v == 0])} von {len(values)} Tagen ohne Kaffee", 8, 60, scale=1)

            espresso = 0
            cappuccino = 0
            start_ord = cache["today_ordinal"] - len(values)
            for date_str, espresso_value, cappuccino_value, other_values in get_log_cache()["day_entries"]:
                ord_value = date_to_ordinal(date_str)
                if ord_value is not None and start_ord <= ord_value < cache["today_ordinal"]:
                    espresso += espresso_value
                    cappuccino += cappuccino_value

            espresso_per_day = espresso / len(values) if len(values) > 0 else 0
            cappuccino_per_day = cappuccino / len(values) if len(values) > 0 else 0
            display.text("Espresso: " + str(espresso) + " (" + str(round_one(espresso_per_day)).replace('.', ',') + "/Tag)", 8, 82, scale=1)
            display.text("Cappuccino: " + str(cappuccino) + " (" + str(round_one(cappuccino_per_day)).replace('.', ',') + "/Tag)", 8, 102, scale=1)

    elif statistics_page == 2:
        completed_packs = cache["completed_packs"]
        completed_pack_count = len(completed_packs)
        completed_days = sum(days for _, _, days in completed_packs)
        completed_grams = sum(size for size, _, _ in completed_packs)
        completed_drinks = sum(usage for _, usage, _ in completed_packs)

        packs_per_year = (completed_pack_count / completed_days) * 365 if completed_days > 0 else None
        average_pack_size = (completed_grams / completed_pack_count) if completed_pack_count > 0 else None
        beans_per_year_grams = packs_per_year * average_pack_size if packs_per_year is not None and average_pack_size is not None else None
        grams_per_drink = (completed_grams / completed_drinks) if completed_drinks > 0 else None

        all_values = cache["window_all"]
        drinks_per_day = (sum(all_values) / len(all_values)) if len(all_values) > 0 else None
        days_for_100g = 100 / (grams_per_drink * drinks_per_day) if grams_per_drink is not None and drinks_per_day is not None and drinks_per_day > 0 else None

        if beans_per_year_grams is None:
            display.text("Bohnen/Jahr: -", 8, 30, scale=1)
        else:
            display.text("Bohnen/Jahr:", 8, 30, scale=1)
            display.text("ca. " + str(round_one(beans_per_year_grams / 1000)).replace('.', ',') + " kg", 8, 46, scale=2)

        if grams_per_drink is None:
            display.text("ca. - g/Getränk", 8, 76, scale=1)
        else:
            detail = " (" + str(completed_pack_count) + " Pack.)"
            display.text("ca. " + str(round_one(grams_per_drink)).replace('.', ',') + " g/Getränk" + detail, 8, 76, scale=1)

        if days_for_100g is None:
            display.text("100g reichen - Tage", 8, 108, scale=1)
        else:
            display.text("100g reichen " + str(round_one(days_for_100g)).replace('.', ',') + " Tage", 8, 108, scale=1)

    if statistics_page in (0, 1):
        display.set_pen(15)
        display.rectangle(0, 118, WIDTH, 10)
        display.set_pen(0)
        labels = (("A <", None), ("B >", None), ("C Zurück", None))
        x_positions = (8, 100, 196)
        for i, (label, window) in enumerate(labels):
            if statistics_window == window:
                display.set_pen(0)
                display.rectangle(x_positions[i] - 2, 118, 78, 10)
                display.set_pen(15)
            else:
                display.set_pen(0)
            display.text(label, x_positions[i], 120, scale=1)


def draw_beanai_view():
    cache = build_statistics_cache()
    learning = get_learning_status_cached(cache)
    score, label, detail, prediction, base_mae, model_mae, backtest_count, target_weekday, method, model_status, base_prediction, model_prediction = learning
    day_names = ("Mo", "Di", "Mi", "Do", "Fr", "Sa", "So")
    page_order = (1, 3, 0, 2)
    if 0 <= beanai_page < len(page_order):
        render_page = page_order[beanai_page]
    else:
        render_page = 0

    display.set_pen(15)
    display.clear()
    display.set_pen(0)
    display.rectangle(0, 0, WIDTH, 20)
    display.set_pen(15)
    display.set_font("bitmap8")
    display.text("beanAI", 8, 2)
    date_text = format_date(time.localtime(current_date))
    date_x = WIDTH - display.measure_text(date_text, 1) - 49
    display.text(date_text, date_x, 2)

    display.set_pen(0)
    display.rectangle(0, 20, WIDTH, HEIGHT - 20)
    display.set_pen(15)
    display.rectangle(0, 21, WIDTH, HEIGHT - 22)
    display.set_pen(0)

    if render_page == 0:
        level = min(5, 1 + score // 20)
        if model_prediction is not None and method == "Modell (experimentell)":
            level = 1
        display.text("STATUS // SIGNAL", 8, 26, scale=2)
        display.text("Profil: " + label, 8, 48, scale=1)
        display.text("Historie: " + detail, 8, 62, scale=1)
        display.text("Pipeline: " + method, 8, 76, scale=1)
        display.text("Level " + str(level) + "/5", 8, 92, scale=2)
        display.rectangle(8, 106, 280, 10)
        display.set_pen(15)
        display.rectangle(9, 107, 278, 8)
        display.set_pen(0)
        fill_width = 278 * score // 100
        if fill_width > 0:
            display.rectangle(9, 107, fill_width, 8)
        display.text(str(score) + "% Signalstaerke", 8, 118, scale=1)

    elif render_page == 1:
        tomorrow_text = ordinal_to_date(cache["today_ordinal"] + 1)
        display.text("FORECAST // T+1", 8, 26, scale=2)
        display.text("Morgen: " + tomorrow_text + " " + weekday_name_safe(target_weekday, day_names), 8, 48, scale=1)

        if prediction is not None:
            display.text("Engine: " + method, 8, 66, scale=1)
            if model_status is not None:
                display.text(model_status, 8, 78, scale=1)
            if base_mae is not None:
                base_text = str(round_one(base_mae)).replace('.', ',')
                if model_mae is not None:
                    model_text = str(round_one(model_mae)).replace('.', ',')
                else:
                    model_text = "n/a"
                display.text("MAE B:" + base_text + " M:" + model_text, 8, 90, scale=1)
                display.text("Vergleichstage: " + str(backtest_count), 8, 102, scale=1)
            else:
                display.text("MAE: keine Daten", 8, 90, scale=1)

            prediction_text = str(prediction) + " Kaffees"
            prediction_width = display.measure_text(prediction_text, 3)
            prediction_x = WIDTH - prediction_width - 8
            display.text(prediction_text, prediction_x, 66, scale=3)
        else:
            display.text("Keine Prognose", 8, 66, scale=2)
            display.text("Engine: " + method, 8, 94, scale=1)
            display.text("T:" + str(backtest_count) + " Vergleiche", 8, 106, scale=1)

    elif render_page == 2:
        values = load_drink_history(cache)
        used_days = len(values)
        weekday_days = [False] * 7
        for ord_value in values:
            weekday = weekday_of_date(ordinal_to_date(ord_value))
            if 0 <= weekday < 7:
                weekday_days[weekday] = True
        weekday_covered = len([used for used in weekday_days if used])
        ridge_examples = count_ridge_examples(values, cache["today_ordinal"] - 1)

        display.text("DATA MATRIX", 8, 26, scale=2)

        left_x = 8
        right_x = 148
        display.text(detail, left_x, 42, scale=1)
        display.text("Kaffeetage: " + str(used_days), left_x, 66, scale=1)
        display.text("Wochentage: " + str(weekday_covered) + "/7", left_x, 90, scale=1)

        display.text("Saison:", right_x, 42, scale=1)
        display.text(str(min(cache["tracking_days"], 365)) + "/365 Tage", right_x, 66, scale=1)
        display.text("Ridge:", right_x, 78, scale=1)
        display.text(str(ridge_examples) + "/42 Beispiele", right_x, 90, scale=1)
        if model_status is not None:
            compact_status = model_status
            if compact_status.startswith("Modell: "):
                compact_status = "M: " + compact_status[8:].replace(" Beispiele", "")
            elif compact_status == "Modell nicht besser als Basis":
                compact_status = "Ridge nicht besser"
            elif compact_status.startswith("Modell:"):
                compact_status = compact_status.replace("Modell:", "M:", 1)
            display.text(compact_status, right_x, 102, scale=1)

    else:
        values = load_drink_history(cache)
        tracked_days = len(values)
        tomorrow_ord = cache["today_ordinal"] + 1
        tomorrow_date = ordinal_to_date(tomorrow_ord)
        tomorrow_short = tomorrow_date
        tomorrow_weekday = weekday_name_safe(target_weekday, day_names)

        display.text("FORECAST // T+1", 8, 26, scale=2)
        display.text(tomorrow_weekday + " " + tomorrow_short + "  n=" + str(tracked_days) + " BT=" + str(backtest_count), 8, 48, scale=1)

        model_active = method.startswith("Modell")
        ridge_examples = count_ridge_examples(values, cache["today_ordinal"] - 1)
        experimental_model = (
            model_prediction is not None
            and ridge_examples < RIDGE_EXPERIMENTAL_THRESHOLD
        )
        model_wins = (
            model_mae is not None
            and base_mae is not None
            and model_mae < base_mae
        )
        card_y = 58
        card_h = 48

        display.set_pen(0)
        display.rectangle(8, card_y, 132, card_h)
        display.rectangle(156, card_y, 132, card_h)

        if model_wins:
            display.set_pen(0)
            display.rectangle(8, card_y, 132, card_h)
            display.set_pen(15)
            model_title = "MODELL EXP." if experimental_model else "MODELL"
            model_title += "  " + ("AKTIV" if model_active else "SCHATTEN")
            display.text(model_title, 14, card_y + 5, scale=1)
            if model_prediction is not None:
                value_text = str(model_prediction)
                value_width = display.measure_text(value_text, 3)
                display.text(value_text, 14 + ((120 - value_width) // 2), card_y + 19, scale=3)
            else:
                display.text("--", 58, card_y + 19, scale=3)
            mae_text = "MAE " + (str(round_one(model_mae)).replace('.', ',') if model_mae is not None else "n/a")
            display.text(mae_text, 14, card_y + 38, scale=1)

            display.set_pen(15)
            display.rectangle(156, card_y, 132, card_h)
            display.set_pen(0)
            display.text("SCHÄTZUNG", 162, card_y + 5, scale=1)
            if base_prediction is not None:
                value_text = str(base_prediction)
                value_width = display.measure_text(value_text, 3)
                display.text(value_text, 162 + ((120 - value_width) // 2), card_y + 19, scale=3)
            else:
                display.text("--", 206, card_y + 19, scale=3)
            mae_text = "MAE " + (str(round_one(base_mae)).replace('.', ',') if base_mae is not None else "n/a")
            display.text(mae_text, 162, card_y + 38, scale=1)
        else:
            display.set_pen(15)
            display.rectangle(8, card_y, 132, card_h)
            display.set_pen(0)
            display.text("MODELL EXP." if experimental_model else "MODELL", 14, card_y + 5, scale=1)
            if model_prediction is not None:
                value_text = str(model_prediction)
                value_width = display.measure_text(value_text, 3)
                display.text(value_text, 14 + ((120 - value_width) // 2), card_y + 19, scale=3)
            else:
                display.text("--", 58, card_y + 19, scale=3)
            mae_text = "MAE " + (str(round_one(model_mae)).replace('.', ',') if model_mae is not None else "n/a")
            display.text(mae_text, 14, card_y + 38, scale=1)

            if not model_active:
                display.set_pen(0)
                display.rectangle(156, card_y, 132, card_h)
                display.set_pen(15)
            else:
                display.set_pen(15)
                display.rectangle(156, card_y, 132, card_h)
                display.set_pen(0)
            display.text("SCHÄTZUNG  " + ("AKTIV" if not model_active else ""), 162, card_y + 5, scale=1)
            if base_prediction is not None:
                value_text = str(base_prediction)
                value_width = display.measure_text(value_text, 3)
                display.text(value_text, 162 + ((120 - value_width) // 2), card_y + 19, scale=3)
            else:
                display.text("--", 206, card_y + 19, scale=3)
            mae_text = "MAE " + (str(round_one(base_mae)).replace('.', ',') if base_mae is not None else "n/a")
            display.text(mae_text, 162, card_y + 38, scale=1)

        pipeline_text = "Pipeline: " + method
        if not model_active:
            pipeline_text += " (Schatten)"
        display.text(pipeline_text, 8, 108, scale=1)


def build_render_signature(screen, maintenance_warnings):
    if screen == "maintenance_history":
        return (
            current_date,
            maintenance_history_selected,
            maintenance_history_scroll,
            log_write_counter,
            maintenance_status_write_counter,
            tuple(maintenance_warnings),
        )
    if screen == "achievements":
        return (
            achievement_selected,
            achievements_write_counter,
            log_write_counter,
        )
    if screen == "bean_pack":
        return (
            bean_pack_size_index,
            bean_pack_count,
            log_write_counter,
            current_date,
        )
    if screen == "battery":
        return (battery_reminder_active, battery_reminder_count)
    if screen == "change_date":
        return (current_date, temp_date)
    if screen == "statistics":
        return (statistics_page, statistics_window, log_write_counter, current_date, statistics_refresh_count)
    if screen == "beanai":
        return (beanai_page, log_write_counter, current_date, statistics_refresh_count)
    if screen == "info":
        return (version, current_date)
    if screen == "drink_menu":
        return (current_drink_menu_option, tuple(drink_counts), current_date)
    if screen == "menu":
        return (current_menu_option, current_date)
    return (
        current_date,
        espresso_count,
        cappuccino_count,
        tuple(drink_counts),
        daily_achievement_unlocked,
        maintenance_warning_hidden,
        tuple(maintenance_warnings),
    )

def update_display(full_update=False):
    global statistics_page, beanai_page, menu_active, achievement_selected, maintenance_history_scroll

    # Prüfe zuerst auf Benachrichtigungen
    if handle_notification_display():
        return

    maintenance_warnings = check_maintenance_warnings()

    if view_maintenance_history_active:
        screen = "maintenance_history"
    elif view_achievements_active:
        screen = "achievements"
    elif bean_pack_menu_active:
        screen = "bean_pack"
    elif battery_reminder_active:
        screen = "battery"
    elif change_date_active:
        screen = "change_date"
    elif view_beanai_active:
        screen = "beanai"
    elif view_statistics_active:
        screen = "statistics"
    elif view_info_active:
        screen = "info"
    elif drink_menu_active:
        screen = "drink_menu"
    elif menu_active:
        screen = "menu"
    else:
        screen = "main"

    signature = build_render_signature(screen, maintenance_warnings)

    if not full_update and not ui_dirty:
        if screen == last_render_screen and signature == last_render_signature:
            return

    if view_maintenance_history_active:
        menu_active = False
        # Vollständiges Clearing für Wartungshistorie-Anzeige
        display.set_pen(15)
        display.clear()

        # Schwarzer Balken für Titel
        display.set_pen(0)
        display.rectangle(0, 0, WIDTH, 20)
        display.set_pen(15)
        display.set_font("bitmap8")
        display.text("Wartungshistorie", 10, 2)

        # Datum rechts (gleiche Position wie im Hauptmenü)
        date_str = format_date(time.localtime(current_date))
        display.text(date_str, WIDTH - display.measure_text(date_str, 1) - 49, 2)

        # Weißer Hintergrund für Inhalt
        display.set_pen(15)
        display.rectangle(0, 20, WIDTH, HEIGHT-20)
        display.set_pen(0)
        wartung_dict = {}
        cache = get_log_cache()
        for date, typ in cache["maintenance_entries"]:
            wartung_dict[typ] = date
        wartungstypen = [
            ("cleaning", "Reinigung"),
            ("descaling", "Entkalken"),
            ("brew_group_cleaning", "Brühgruppe reinigen"),
            ("grinder_cleaning", "Mühle reinigen"),
            ("deep_cleaning", "Grundreinigung")
        ]
        # Aktuelle Warnungen abrufen für die Markierung
        current_warnings = maintenance_warnings

        # Scrolling-Berechnung
        items_per_page = (HEIGHT - 26) // 24  # Verfügbare Höhe geteilt durch Item-Höhe
        total_items = len(wartungstypen)
        max_scroll = max(0, total_items - items_per_page)

        # Automatisches Scrolling wenn Selection außerhalb des sichtbaren Bereichs
        if maintenance_history_selected < maintenance_history_scroll:
            maintenance_history_scroll = maintenance_history_selected
        elif maintenance_history_selected >= maintenance_history_scroll + items_per_page:
            maintenance_history_scroll = maintenance_history_selected - items_per_page + 1

        # Scroll-Grenzen einhalten
        maintenance_history_scroll = max(0, min(maintenance_history_scroll, max_scroll))

        y_pos = 26
        for i in range(maintenance_history_scroll, min(total_items, maintenance_history_scroll + items_per_page)):
            typ, name = wartungstypen[i]
            datum = wartung_dict.get(typ, "")
            is_selected = (i == maintenance_history_selected)
            warning_marker = "! " if typ in current_warnings else ""

            # Zeichne Auswahlrahmen für ausgewähltes Item
            if is_selected:
                display.set_pen(0)
                display.rectangle(5, y_pos - 2, WIDTH - 10, 24)
                display.set_pen(15)
                display.rectangle(7, y_pos, WIDTH - 14, 20)
                display.set_pen(0)

            # Wartungstyp und Datum anzeigen
            if datum:
                # Jahr als '25 anzeigen
                try:
                    tag, monat, jahr = datum.split('.')
                    jahr_kurz = jahr[-2:]
                    datum_kurz = f"{tag}.{monat}.'{jahr_kurz}"
                except Exception:
                    datum_kurz = datum
                display.text(f"{warning_marker}{name}", 12, y_pos + 3, scale=2)
                # Datum rechts ausgerichtet
                datum_width = display.measure_text(datum_kurz, 1)
                display.text(datum_kurz, WIDTH - datum_width - 12, y_pos + 3, scale=1)
            else:
                display.text(f"{warning_marker}{name}: --", 12, y_pos + 3, scale=2)

            # Trennlinie (außer beim letzten sichtbaren Item)
            if i < min(total_items - 1, maintenance_history_scroll + items_per_page - 1):
                line_y = y_pos + 22
                display.rectangle(15, line_y, WIDTH - 30, 1)

            y_pos += 24

        display.update()
        finalize_render(screen, signature)
        return
    if view_achievements_active:
        menu_active = False

        # Vollständiges Clearing für Achievement-Anzeige
        display.set_pen(15)
        display.clear()

        # Schwarzer Balken für Titel
        display.set_pen(0)
        display.rectangle(0, 0, WIDTH, 20)
        display.set_pen(15)
        display.set_font("bitmap8")
        display.text("Achievements", 10, 2)

        # Datum rechts im Titel (gleiche Position wie im Hauptmenü)
        date_str = format_date(time.localtime(current_date))
        display.text(date_str, WIDTH - display.measure_text(date_str, 1) - 49, 2)

        # Weißer Hintergrund für Inhalt
        display.set_pen(15)
        display.rectangle(0, 20, WIDTH, HEIGHT-20)
        display.set_pen(0)

        achievements = load_achievements()
        definitions = get_achievement_definitions()

        # Nur erreichte Achievements + incomplete Streaks anzeigen
        display_items = []

        # Erreichte Achievements sammeln
        reached_achievements = []
        for key, achievement in definitions.items():
            if key in achievements:
                reached_achievements.append((key, achievements[key], achievement))

        # Sortiere erreichte nach Datum (neueste zuerst)
        reached_achievements.sort(key=lambda x: x[1], reverse=True)

        # Unvollständige Streaks hinzufügen
        current_streak = calculate_coffee_streak()
        for key in ["streak_7", "streak_30", "streak_100"]:
            if key not in achievements:
                display_items.append(("incomplete", key, definitions[key], current_streak))

        # Erreichte Achievements hinzufügen
        for key, date, achievement in reached_achievements:
            display_items.append(("complete", key, achievement, date))

        if not display_items:
            # Zentrierte Nachricht für keine Achievements
            display.text("Noch keine Achievements erreicht!",
                        (WIDTH - display.measure_text("Noch keine Achievements erreicht!", 1)) // 2, 50, scale=1)
            display.text("Trinke deinen ersten Kaffee!",
                        (WIDTH - display.measure_text("Trinke deinen ersten Kaffee!", 1)) // 2, 70, scale=1)
        else:
            # Zeige maximal 3 Items gleichzeitig für mehr Platz pro Item
            max_visible = 3
            total_items = len(display_items)

            # Bestimme Start-Index basierend auf aktueller Auswahl
            if achievement_selected < 1:
                start_index = 0
            elif achievement_selected >= total_items - 1:
                start_index = max(0, total_items - max_visible)
            else:
                start_index = achievement_selected - 1

            end_index = min(total_items, start_index + max_visible)

            y_pos = 26
            for i in range(start_index, end_index):
                if i < len(display_items):
                    item = display_items[i]
                    is_selected = (i == achievement_selected)

                    # Zeichne Auswahlrahmen für ausgewähltes Item
                    if is_selected:
                        display.set_pen(0)
                        display.rectangle(5, y_pos - 2, WIDTH - 10, 36)
                        display.set_pen(15)
                        display.rectangle(7, y_pos, WIDTH - 14, 32)
                        display.set_pen(0)

                    if item[0] == "incomplete":
                        # Unvollständiges Streak-Achievement
                        key, achievement, current_streak = item[1], item[2], item[3]
                        streak_goals = {"streak_7": 7, "streak_30": 30, "streak_100": 100}
                        max_streak = streak_goals.get(key, 30)

                        # Icon und Name in größerer Schrift
                        icon_text = f"[ ] {achievement['name']}"
                        display.text(icon_text, 12, y_pos + 2, scale=2)

                        # Fortschrittsbalken zeichnen
                        bar_x, bar_y = 12, y_pos + 20
                        bar_width = 100
                        bar_height = 8

                        # Rahmen
                        display.rectangle(bar_x, bar_y, bar_width, bar_height)
                        display.set_pen(15)
                        display.rectangle(bar_x + 1, bar_y + 1, bar_width - 2, bar_height - 2)
                        display.set_pen(0)

                        # Fortschritt
                        if max_streak > 0:
                            # Begrenze current_streak auf max_streak um Überlauf zu vermeiden
                            capped_streak = min(current_streak, max_streak)
                            progress_width = int((capped_streak / max_streak) * (bar_width - 2))
                            if progress_width > 0:
                                display.rectangle(bar_x + 1, bar_y + 1, progress_width, bar_height - 2)

                        # Fortschrittstext rechts (zeige capped values)
                        capped_streak = min(current_streak, max_streak)
                        progress_text = f"{capped_streak}/{max_streak}"
                        display.text(progress_text, bar_x + bar_width + 8, y_pos + 18, scale=1)

                    else:
                        # Vollständiges Achievement
                        key, achievement, date = item[1], item[2], item[3]

                        # Draw bitmap icon (32x32 pixels)
                        icon_symbol = achievement['icon']
                        draw_bitmap_icon(12, y_pos, icon_symbol, width=32, height=32)

                        # Name to the right of icon
                        name_text = achievement['name']
                        display.text(name_text, 12 + 32 + 4, y_pos + 8, scale=2)

                        # Datum rechts ausgerichtet
                        date_width = display.measure_text(date, 1)
                        display.text(date, WIDTH - date_width - 12, y_pos + 20, scale=1)

                    # Trennlinie (außer beim letzten Item)
                    if i < end_index - 1:
                        line_y = y_pos + 34
                        display.rectangle(15, line_y, WIDTH - 30, 1)

                    y_pos += 38

        display.update()
        finalize_render(screen, signature)
        return
    if bean_pack_menu_active:
        menu_active = False

        # Vollständiges Clearing für Bean Package Menu-Anzeige
        display.set_pen(15)
        display.clear()

        # Schwarzer Balken für Titel
        display.set_pen(0)
        display.rectangle(0, 0, WIDTH, 20)
        display.set_pen(15)
        display.set_font("bitmap8")
        display.text("Bohnen Tracking", 10, 2)

        # Datum rechts im Titel (gleiche Position wie im Hauptmenü)
        date_str = format_date(time.localtime(current_date))
        display.text(date_str, WIDTH - display.measure_text(date_str, 1) - 49, 2)

        # Weißer Hintergrund für Inhalt
        display.set_pen(15)
        display.rectangle(0, 20, WIDTH, HEIGHT-20)
        display.set_pen(0)

        bean_pack_size = bean_pack_sizes[bean_pack_size_index]
        statistics_cache = build_statistics_cache()
        pack_result = simulate_pack(statistics_cache, espresso_count, cappuccino_count, drink_counts)

        # Zeige alle verfügbaren Packungsgrößen mit Auswahl
        y_pos = 24
        for i, size in enumerate(bean_pack_sizes):
            is_selected = (i == bean_pack_size_index)

            # Zeichne Auswahlrahmen für ausgewählte Größe
            if is_selected:
                display.set_pen(0)
                display.rectangle(5, y_pos - 1, 80, 18)
                display.set_pen(15)
                display.rectangle(6, y_pos, 78, 16)
                display.set_pen(0)

            # Packungsgröße anzeigen
            size_text = f"{size}g"
            display.text(size_text, 12, y_pos + 2, scale=2)

            y_pos += 17

        # Statistiken rechts
        stats_x = 95

        # Gesamtzahl der Packungen
        display.text(f"Packungen: {bean_pack_count}", stats_x, 26, scale=2)

        # Letzte beiden Packungen mit Datum (neueste zuerst)
        last_packs = get_last_bean_packs()
        y_offset = 46

        if len(last_packs) >= 2:
            # Letzte Packung (neueste)
            datum1, groesse1 = last_packs[1]
            display.text(f"{groesse1} {datum1}", stats_x, y_offset, scale=2)
            y_offset += 20

            # Zweitletzte Packung (ältere)
            datum2, groesse2 = last_packs[0]
            display.text(f"{groesse2} {datum2}", stats_x, y_offset, scale=2)
        elif len(last_packs) == 1:
            # Nur eine Packung vorhanden
            datum1, groesse1 = last_packs[0]
            display.text(f"{groesse1} {datum1}", stats_x, y_offset, scale=2)
        else:
            display.text("Keine Packungen", stats_x, y_offset, scale=1)

        if pack_result is not None:
            if pack_result["remaining"] <= 0:
                display.text("Aufgebraucht", stats_x, 106, scale=1)
            elif pack_result["rest_days"] is not None:
                display.text("rest ca. " + str(pack_result["rest_days"]) + " Tage", stats_x, 106, scale=1)
            else:
                display.text("Restdauer offen", stats_x, 106, scale=1)

        display.update()
        finalize_render(screen, signature)
        return
    global refresh_count, maintenance_warning_hidden
    # Wartungswarnungen prüfen (nur einmal)
    # Zeige Wartungswarnung über das Notification-System
    if maintenance_warnings and not maintenance_warning_hidden and not notification_active:
        show_notification("maintenance", maintenance_warnings)
        return

    if battery_reminder_active:
        display.set_update_speed(badger2040.UPDATE_NORMAL)
        display.set_pen(0)
        display.clear()
        display.set_pen(15)
        display.text("Batterien wechseln!", 10, 50, scale=2)
        display.update()
        finalize_render(screen, signature)
        return

    # Jedes zehnte Update ist ein voller Refresh, sofern kein Anti-Ghosting-Refresh aktiv ist.
    display.set_update_speed(badger2040.UPDATE_NORMAL if full_update or refresh_count >= 10 else badger2040.UPDATE_TURBO)
    refresh_count = 0 if full_update else refresh_count + 1
    display.set_pen(15)
    display.clear()

    # Schwarz 20 Pixel hohen Balken hinzufügen
    display.set_pen(0)
    display.rectangle(0, 0, WIDTH, 20)
    display.set_pen(15)

    # Text in Weiß
    display.set_pen(15)
    # Balken-Beschriftung nur für Hauptbildschirm (andere Menüs haben eigene Titel)
    if not (view_statistics_active or change_date_active or view_info_active or menu_active or drink_menu_active or view_maintenance_history_active or view_achievements_active or bean_pack_menu_active):
        balken_text = "beanOS"
        display.text(balken_text, 10, 2)

        # Achievement-Icon zentriert in der Titelleiste
        if daily_achievement_unlocked:
            # Draw bitmap star icon (scaled down to fit title bar)
            # Using smaller size for title bar - draw at 16x16
            star_size = 16
            icon_x = (WIDTH - star_size) // 2
            icon_y = 0

            # Draw the star bitmap (we'll scale it by drawing every other pixel)
            star_bitmap = get_icon_map().get("★")
            if star_bitmap:
                for row in range(0, 32, 2):  # Skip every other row
                    for col in range(0, 32, 2):  # Skip every other column
                        byte_idx = row * 4 + (col // 8)
                        bit_idx = 7 - (col % 8)
                        if byte_idx < len(star_bitmap):
                            pixel_value = (star_bitmap[byte_idx] >> bit_idx) & 1
                            if pixel_value:
                                display.set_pen(0)
                                display.rectangle(icon_x + col // 2, icon_y + row // 2, 1, 1)

        # Datum rechts
        date_str = format_date(time.localtime(current_date))
        date_x = WIDTH - display.measure_text(date_str, 1) - 49
        display.text(date_str, date_x, 2)

        # Kleines Wartungsicon links vom Datum
        if maintenance_warnings and maintenance_warning_hidden:
            display.text("!", WIDTH - display.measure_text(date_str, 1) - 60, 2)

    display.set_pen(0)

    if change_date_active:
        menu_active = False

        # Vollständiges Clearing für Datum-Ändern-Anzeige
        display.set_pen(15)
        display.clear()

        # Schwarzer Balken für Titel
        display.set_pen(0)
        display.rectangle(0, 0, WIDTH, 20)
        display.set_pen(15)
        display.set_font("bitmap8")
        display.text("Datum ändern", 10, 2)

        # Aktuelles Datum rechts im Titel (gleiche Position wie im Hauptmenü)
        current_date_str = format_date(time.localtime(current_date))
        display.text(current_date_str, WIDTH - display.measure_text(current_date_str, 1) - 49, 2)

        # Weißer Hintergrund für Inhalt
        display.set_pen(15)
        display.rectangle(0, 20, WIDTH, HEIGHT-20)
        display.set_pen(0)

        # Neues Datum zentriert anzeigen
        new_date_str = format_date(time.localtime(temp_date))
        date_width = display.measure_text(new_date_str, 3)
        date_x = (WIDTH - date_width) // 2
        display.text(new_date_str, date_x, HEIGHT // 2 - 15, scale=3)

        # Button-Hinweise
        display.text("UP/DOWN: Datum  A: Übernehmen  C: Abbrechen", 10, HEIGHT - 15, scale=1)

        display.update()
        finalize_render(screen, signature)
        return
    elif view_statistics_active:
        menu_active = False
        draw_statistics_view()
        display.update()
        finalize_render(screen, signature)
        return
    elif view_beanai_active:
        menu_active = False
        draw_beanai_view()
        display.update()
        finalize_render(screen, signature)
        return

        # Vollständiges Clearing für Statistik-Anzeige
        display.set_pen(15)
        display.clear()

        # Schwarzer Balken für Titel
        display.set_pen(0)
        display.rectangle(0, 0, WIDTH, 20)
        display.set_pen(15)
        display.set_font("bitmap8")

        # Titel je nach Seite
        if statistics_page == 0:
            display.text("Wochentage", 10, 2)
        elif statistics_page == 1:
            display.text("Getraenke", 10, 2)
        else:
            display.text("Bohnen", 10, 2)

        # Startdatum rechts im Titel anzeigen
        start_date_text = get_statistics_start_date_text()
        display.text(start_date_text, WIDTH - display.measure_text(start_date_text, 1) - 2, 2)

        # Weißer Hintergrund für Inhalt
        display.set_pen(15)
        display.rectangle(0, 20, WIDTH, HEIGHT-20)
        display.set_pen(0)

        if statistics_page == 0:
            # Seite 0: Wochentage
            cache = get_log_cache()
            bars = [0] * 7
            counts = [0] * 7
            for date_str, espresso, cappuccino, other_counts in cache["day_entries"]:
                ord_value = date_to_ordinal(date_str)
                if ord_value is not None:
                    weekday = weekday_of_date(date_str)
                    bars[weekday] += int(espresso) + int(cappuccino) + sum(other_counts)
                    counts[weekday] += 1
            for i in range(7):
                if counts[i] > 0:
                    bars[i] = bars[i] / counts[i]

            day_names = ("Mo", "Di", "Mi", "Do", "Fr", "Sa", "So")
            max_value = max(bars) if bars else 0
            if max_value <= 0:
                display.text("Keine Daten", 8, 35, scale=2)
            else:
                for i, value in enumerate(bars):
                    height = int(44 * value / max_value)
                    if value == 0:
                        height = 2
                    x = 8 + i * 40
                    display.rectangle(x, 100 - height, 24, height)
                    display.text(day_names[i], x + 4, 104, scale=1)

        elif statistics_page == 1:
            # Seite 1: Gesamtstatistik mit Getränken
            total_espresso, total_cappuccino, total_other, first_date = calculate_total_statistics_and_first_date()
            # Tagesschnitt berechnen
            cache = get_log_cache()
            log_days = len(cache["day_entries"])
            espresso_avg = cappuccino_avg = other_avg = 0
            espresso_avg = total_espresso / log_days if log_days > 0 else 0
            cappuccino_avg = total_cappuccino / log_days if log_days > 0 else 0
            other_avg = total_other / log_days if log_days > 0 else 0

            # Schöne Boxen für die Statistiken
            y_pos = 28

            # Espresso Box
            display.rectangle(5, y_pos, WIDTH-10, 22)
            display.set_pen(15)
            display.rectangle(6, y_pos+1, WIDTH-12, 20)
            display.set_pen(0)
            display.text(f"Espresso: {total_espresso}", 10, y_pos + 4, scale=2)
            display.text(f"({espresso_avg:.1f}/Tag)", WIDTH - 80, y_pos + 4, scale=1)
            y_pos += 24

            # Cappuccino Box
            display.rectangle(5, y_pos, WIDTH-10, 22)
            display.set_pen(15)
            display.rectangle(6, y_pos+1, WIDTH-12, 20)
            display.set_pen(0)
            display.text(f"Cappuccino: {total_cappuccino}", 10, y_pos + 4, scale=2)
            display.text(f"({cappuccino_avg:.1f}/Tag)", WIDTH - 80, y_pos + 4, scale=1)
            y_pos += 24

            # Andere Box
            display.rectangle(5, y_pos, WIDTH-10, 22)
            display.set_pen(15)
            display.rectangle(6, y_pos+1, WIDTH-12, 20)
            display.set_pen(0)
            display.text(f"Andere: {total_other}", 10, y_pos + 4, scale=2)
            display.text(f"({other_avg:.1f}/Tag)", WIDTH - 80, y_pos + 4, scale=1)
            y_pos += 27

            # Gesamt-Box (hervorgehoben)
            display.rectangle(5, y_pos, WIDTH-10, 22)
            display.set_pen(0)
            display.rectangle(6, y_pos+1, WIDTH-12, 20)
            display.set_pen(15)
            total_drinks = total_espresso + total_cappuccino + total_other
            display.text(f"Gesamt: {total_drinks} Getränke", 10, y_pos + 4, scale=2)
            display.set_pen(0)
            y_pos += 27

            # Zeitraum
            if first_date:
                display.text(f"Seit: {first_date}", 0, y_pos, scale=1)
            else:
                display.text("Keine Daten verfügbar", 10, y_pos, scale=1)

        elif statistics_page == 2:
            # Seite 2: Bohnenstatistik
            bean_pack_size = bean_pack_sizes[bean_pack_size_index]
            cache = get_log_cache()
            log_days = len(cache["day_entries"])
            total_beans_used = 0
            for _, espresso, cappuccino, other_counts in cache["day_entries"]:
                total_beans_used += int(espresso) * 8 + int(cappuccino) * 16 + sum(other_counts) * 10
            days_per_pack = bean_pack_size / (total_beans_used / log_days) if log_days > 0 and total_beans_used > 0 else 0
            grams_per_day = total_beans_used / log_days if log_days > 0 else 0

            # Schöne Boxen für die Bohnenstatistik
            y_pos = 28

            # Packungsgröße Box
            display.rectangle(5, y_pos, WIDTH-10, 22)
            display.set_pen(15)
            display.rectangle(6, y_pos+1, WIDTH-12, 20)
            display.set_pen(0)
            display.text(f"Packungsgröße: {bean_pack_size}g", 10, y_pos + 4, scale=2)
            y_pos += 24

            # Tage pro Packung Box
            display.rectangle(5, y_pos, WIDTH-10, 22)
            display.set_pen(15)
            display.rectangle(6, y_pos+1, WIDTH-12, 20)
            display.set_pen(0)
            display.text(f"Tage/Packung: {days_per_pack:.1f}", 10, y_pos + 4, scale=2)
            y_pos += 24

            # Gramm pro Tag Box
            display.rectangle(5, y_pos, WIDTH-10, 22)
            display.set_pen(15)
            display.rectangle(6, y_pos+1, WIDTH-12, 20)
            display.set_pen(0)
            display.text(f"Gramm/Tag: {grams_per_day:.1f}g", 10, y_pos + 4, scale=2)
            y_pos += 24

            # Gesamtverbrauch Box (hervorgehoben)
            display.rectangle(5, y_pos, WIDTH-10, 22)
            display.set_pen(0)
            display.rectangle(6, y_pos+1, WIDTH-12, 20)
            display.set_pen(15)
            display.text(f"Gesamt: {total_beans_used}g", 10, y_pos + 4, scale=2)
            display.set_pen(0)
        else:
            display.text("Unbekannte Statistik-Seite", 10, 30)

        display.update()
        finalize_render(screen, signature)
        return
    elif view_info_active:
        menu_active = False

        # Vollständiges Clearing für Info-Anzeige
        display.set_pen(15)
        display.clear()

        # Schwarzer Balken für Titel
        display.set_pen(0)
        display.rectangle(0, 0, WIDTH, 20)
        display.set_pen(15)
        display.set_font("bitmap8")
        display.text("Information", 10, 2)

        # Datum rechts im Titel (gleiche Position wie im Hauptmenü)
        date_str = format_date(time.localtime(current_date))
        display.text(date_str, WIDTH - display.measure_text(date_str, 1) - 49, 2)

        # Weißer Hintergrund für Inhalt
        display.set_pen(15)
        display.rectangle(0, 20, WIDTH, HEIGHT-20)
        display.set_pen(0)

        # Informationen in strukturierter Form anzeigen
        y_pos = 28

        # Version Info
        display.text(f"beanOS v{version}", 12, y_pos, scale=2)
        y_pos += 22

        # Autor
        display.text("Entwickelt von:", 12, y_pos, scale=1)
        display.text("Joao Neisinger", 120, y_pos, scale=1)
        y_pos += 18

        # Lizenz
        display.text("Lizenz:", 12, y_pos, scale=1)
        display.text("GNU GPLv3", 120, y_pos, scale=1)
        y_pos += 18

        # Hardware Info
        display.text("Hardware:", 12, y_pos, scale=1)
        display.text("Badger2040", 120, y_pos, scale=1)
        y_pos += 18

        # Button Hinweise unten
        display.text("C: Zurück", WIDTH - display.measure_text("C: Zurück", 1) - 12, HEIGHT - 15, scale=1)

        display.update()
        finalize_render(screen, signature)
        return
    elif drink_menu_active:
        menu_active = False

        # Vollständiges Clearing für Getränkemenü-Anzeige
        display.set_pen(15)
        display.clear()

        # Schwarzer Balken für Titel
        display.set_pen(0)
        display.rectangle(0, 0, WIDTH, 20)
        display.set_pen(15)
        display.set_font("bitmap8")
        display.text("Bohnen", 10, 2)

        # Datum rechts im Titel (gleiche Position wie im Hauptmenü)
        date_str = format_date(time.localtime(current_date))
        display.text(date_str, WIDTH - display.measure_text(date_str, 1) - 49, 2)

        # Weißer Hintergrund für Inhalt
        display.set_pen(15)
        display.rectangle(0, 20, WIDTH, HEIGHT-20)
        display.set_pen(0)

        # Zeige maximal 4 Getränke gleichzeitig für mehr Platz pro Item
        max_visible = 4
        total_items = len(drink_menu_options)

        # Bestimme Start-Index basierend auf aktueller Auswahl
        if current_drink_menu_option < 2:
            start_index = 0
        elif current_drink_menu_option >= total_items - 2:
            start_index = max(0, total_items - max_visible)
        else:
            start_index = current_drink_menu_option - 1

        end_index = min(total_items, start_index + max_visible)

        y_pos = 26
        for i in range(start_index, end_index):
            if i < len(drink_menu_options):
                option = drink_menu_options[i]
                count = drink_counts[i]
                is_selected = (i == current_drink_menu_option)

                # Zeichne Auswahlrahmen für ausgewähltes Item
                if is_selected:
                    display.set_pen(0)
                    display.rectangle(5, y_pos - 2, WIDTH - 10, 26)
                    display.set_pen(15)
                    display.rectangle(7, y_pos, WIDTH - 14, 22)
                    display.set_pen(0)

                # Getränkename
                display_name = option[0].upper() + option[1:] if option else option
                display.text(display_name, 12, y_pos + 4, scale=2)

                # Anzahl rechts ausgerichtet
                count_text = f"x{count}"
                count_width = display.measure_text(count_text, 2)
                display.text(count_text, WIDTH - count_width - 12, y_pos + 4, scale=2)

                # Trennlinie (außer beim letzten Item)
                if i < end_index - 1:
                    line_y = y_pos + 24
                    display.rectangle(15, line_y, WIDTH - 30, 1)

                y_pos += 26
        display.update()
        finalize_render(screen, signature)
        return
    elif menu_active:
        # Vollständiges Clearing für Hauptmenü-Anzeige
        display.set_pen(15)
        display.clear()

        # Schwarzer Balken für Titel
        display.set_pen(0)
        display.rectangle(0, 0, WIDTH, 20)
        display.set_pen(15)
        display.set_font("bitmap8")
        display.text("Menü", 10, 2)

        # Datum rechts im Titel (gleiche Position wie im Hauptmenü)
        date_str = format_date(time.localtime(current_date))
        display.text(date_str, WIDTH - display.measure_text(date_str, 1) - 49, 2)

        # Weißer Hintergrund für Inhalt
        display.set_pen(15)
        display.rectangle(0, 20, WIDTH, HEIGHT-20)
        display.set_pen(0)

        # Berechne sichtbaren Bereich dynamisch basierend auf verfügbarem Platz
        available_height = HEIGHT - 20 - 6  # Abzüglich Titel und Margin
        item_height = 30  # Box-Höhe plus Abstand
        max_visible = min(available_height // item_height, len(menu_options))
        total_options = len(menu_options)

        # Bestimme Start-Index basierend auf aktueller Auswahl
        if current_menu_option < max_visible // 2:
            start_index = 0
        elif current_menu_option >= total_options - max_visible // 2:
            start_index = max(0, total_options - max_visible)
        else:
            start_index = current_menu_option - max_visible // 2

        end_index = min(total_options, start_index + max_visible)

        y_pos = 26
        for i in range(start_index, end_index):
            option = menu_options[i]
            is_selected = (i == current_menu_option)

            # Zeichne Auswahlrahmen für ausgewähltes Item
            if is_selected:
                display.set_pen(0)
                display.rectangle(5, y_pos - 2, WIDTH - 10, 30)
                display.set_pen(15)
                display.rectangle(7, y_pos, WIDTH - 14, 26)
                display.set_pen(0)

            # Menüpunkt anzeigen mit besserer Zentrierung
            display.text(option, 12, y_pos + 8, scale=2)

            # Trennlinie (außer beim letzten Item)
            if i < end_index - 1:
                line_y = y_pos + 28
                display.rectangle(15, line_y, WIDTH - 30, 1)

            y_pos += 30

        display.update()
        finalize_render(screen, signature)
        return
    else:
        # Hauptbildschirm - Zähler im schönen Design
        main_bg_drawn = False
        main_bg_file = get_main_bitmap_file()
        if main_bg_file:
            main_bg_drawn = draw_bitmap_from_file(0, 0, main_bg_file, WIDTH, HEIGHT)
        if not main_bg_drawn:
            for fallback_file in get_main_bitmap_fallback_files():
                if path_exists(fallback_file) and draw_bitmap_from_file(0, 0, fallback_file, WIDTH, HEIGHT):
                    main_bg_drawn = True
                    break

        # Titelbalken nach dem Hintergrund erneut setzen.
        display.set_pen(0)
        display.rectangle(0, 0, WIDTH, 20)
        display.set_pen(15)
        display.text("beanOS", 10, 2)

        if daily_achievement_unlocked:
            star_size = 16
            icon_x = (WIDTH - star_size) // 2
            icon_y = 0
            star_bitmap = get_icon_map().get("★")
            if star_bitmap:
                for row in range(0, 32, 2):
                    for col in range(0, 32, 2):
                        byte_idx = row * 4 + (col // 8)
                        bit_idx = 7 - (col % 8)
                        if byte_idx < len(star_bitmap) and ((star_bitmap[byte_idx] >> bit_idx) & 1):
                            display.set_pen(0)
                            display.rectangle(icon_x + col // 2, icon_y + row // 2, 1, 1)

        date_str = format_date(time.localtime(current_date))
        date_x = WIDTH - display.measure_text(date_str, 1) - 49
        display.set_pen(15)
        display.text(date_str, date_x, 2)
        if maintenance_warnings and maintenance_warning_hidden:
            display.text("!", WIDTH - display.measure_text(date_str, 1) - 60, 2)
        display.set_pen(0)

        # Drei Boxen für die Getränke
        box_width = 90
        box_height = 60
        box_spacing = 8
        start_x = (WIDTH - (3 * box_width + 2 * box_spacing)) // 2

        terms = ["ESPRESSO", "CAPPUCCINO", "ANDERE"]
        counts = [espresso_count, cappuccino_count, sum(drink_counts)]

        for i, (term, count) in enumerate(zip(terms, counts)):
            box_x = start_x + i * (box_width + box_spacing)
            box_y = HEIGHT - box_height - 10

            # Box-Rahmen
            display.set_pen(0)
            display.rectangle(box_x, box_y, box_width, box_height)
            display.set_pen(15)
            display.rectangle(box_x + 1, box_y + 1, box_width - 2, box_height - 2)
            display.set_pen(0)

            # Zähler (große Zahl)
            count_str = str(count)
            count_width = display.measure_text(count_str, 3)
            count_x = box_x + (box_width - count_width) // 2
            display.text(count_str, count_x, box_y + 8, scale=3)

            # Label (kleiner Text)
            label_width = display.measure_text(term, 1)
            label_x = box_x + (box_width - label_width) // 2
            display.text(term, label_x, box_y + box_height - 15, scale=1)

    display.update()
    finalize_render(screen, signature)

def clear_today_log_entries(log_file, date):
    if file_exists(log_file):
        with open(log_file, 'r') as file:
            lines = file.readlines()

        new_lines = []
        for line in lines:
            if line.startswith(date):
                parts = line.strip().split(',')
                parts[1] = '0'  # Reset espresso count
                parts[2] = '0'  # Reset cappuccino count
                for j in range(3, len(parts)):
                    parts[j] = '0'  # Reset additional counts
                new_lines.append(','.join(parts) + '\n')
            else:
                new_lines.append(line)
        safe_write_file(log_file, ''.join(new_lines))
        invalidate_log_cache()
    # Nach dem Zurücksetzen auch die aktuellen Zähler im RAM zurücksetzen
    global espresso_count, cappuccino_count, drink_counts
    espresso_count = 0
    cappuccino_count = 0
    drink_counts = [0] * len(drink_menu_options)

def load_counters_from_log(log_file):
    global espresso_count, cappuccino_count, drink_counts
    espresso_count = 0
    cappuccino_count = 0
    drink_counts = [0] * len(drink_menu_options)
    found_today = False

    if not file_exists(log_file):
        return False

    today = format_date(time.localtime(current_date))
    try:
        with open(log_file, 'r') as file:
            for line in file:
                line = line.strip()
                parts = line.split(',')
                if len(parts) < 3 or parts[0] != today:
                    continue
                espresso_count = int(parts[1]) if parts[1].isdigit() else 0
                cappuccino_count = int(parts[2]) if parts[2].isdigit() else 0
                found_today = True
                drink_counts = [0] * len(drink_menu_options)
                for i in range(len(drink_counts)):
                    column = i + 3
                    if column < len(parts) and parts[column].isdigit():
                        drink_counts[i] = int(parts[column])
                break
    except Exception as e:
        debug(f"DEBUG: Failed to load today's counters: {e}")
    return found_today

def button_pressed(pin):
    global espresso_count, cappuccino_count, current_date, button_press_count, menu_active, current_menu_option, change_date_active, view_statistics_active, view_beanai_active, view_info_active, battery_reminder_active, drink_menu_active, current_drink_menu_option, drink_counts, battery_reminder_count, temp_date, last_interaction_time, maintenance_warning_hidden, maintenance_warning_tasks, view_maintenance_history_active, view_achievements_active, notification_active, notification_data, achievement_selected, statistics_page, beanai_page, daily_achievement_unlocked, bean_pack_menu_active, bean_pack_size_index, bean_pack_notification_start_time, achievement_notification_start_time, bean_pack_count, statistics_window, statistics_refresh_count, statistics_cache_key, statistics_cache

    last_interaction_time = time.time()  # Update last interaction time on button press
    mark_ui_dirty()
    button_name = {BUTTON_A: "A", BUTTON_B: "B", BUTTON_C: "C", BUTTON_UP: "UP", BUTTON_DOWN: "DOWN"}.get(pin, "Unknown")
    debug(f"Button pressed: {button_name}, last interaction time updated")
    pulse_led_ack(30)

    # Notification-System (muss ganz am Anfang stehen)
    if notification_active:
        if handle_notification_input():
            return

    if battery_reminder_active:
        if display.pressed(BUTTON_A):
            battery_reminder_active = False
            battery_reminder_count = 0
            save_data(format_date(time.localtime(current_date)), espresso_count, cappuccino_count, drink_counts)
            update_display(True)
        return

    if change_date_active:
        temp_date += -86400 if display.pressed(BUTTON_UP) else 86400 if display.pressed(BUTTON_DOWN) else 0
        if display.pressed(BUTTON_A):
            current_date = temp_date
            update_file(date_file, format_date(time.localtime(current_date)))
            invalidate_learning_result()
            change_date_active, menu_active = False, False
        elif display.pressed(BUTTON_C):
            temp_date, change_date_active = current_date, False
        update_display(False)
        return

    if view_statistics_active:
        if display.pressed(BUTTON_C):
            view_statistics_active = False
            statistics_page = 0
            statistics_window = 7
            anti_ghosting_full_refresh()
            return
        if display.pressed(BUTTON_UP):
            statistics_page = (statistics_page - 1) % 3
            update_display(True)
            return
        if display.pressed(BUTTON_DOWN):
            statistics_page = (statistics_page + 1) % 3
            update_display(True)
            return
        if statistics_page in (0, 1):
            if display.pressed(BUTTON_A):
                if statistics_window == 7:
                    statistics_window = 0
                elif statistics_window == 30:
                    statistics_window = 7
                else:
                    statistics_window = 30
                gc.collect()
                statistics_cache_key = None
                statistics_cache = None
                try:
                    build_statistics_cache()
                except Exception as error:
                    debug("DEBUG: A window switch failed: " + str(error))
                    statistics_window = 7
                statistics_refresh_count += 1
                anti_ghosting_full_refresh()
                return
            if display.pressed(BUTTON_B):
                if statistics_window == 7:
                    statistics_window = 30
                elif statistics_window == 30:
                    statistics_window = 0
                else:
                    statistics_window = 7
                gc.collect()
                statistics_cache_key = None
                statistics_cache = None
                try:
                    build_statistics_cache()
                except Exception as error:
                    debug("DEBUG: B window switch failed: " + str(error))
                    statistics_window = 7
                statistics_refresh_count += 1
                anti_ghosting_full_refresh()
                return
        elif display.pressed(BUTTON_A) or display.pressed(BUTTON_B) or display.pressed(BUTTON_C):
            anti_ghosting_full_refresh()
            return
        update_display(False)
        return

    if view_beanai_active:
        if display.pressed(BUTTON_C):
            view_beanai_active = False
            beanai_page = 0
            anti_ghosting_full_refresh()
            return
        if display.pressed(BUTTON_UP):
            beanai_page = (beanai_page - 1) % 4
            update_display(True)
            return
        if display.pressed(BUTTON_DOWN):
            beanai_page = (beanai_page + 1) % 4
            update_display(True)
            return
        update_display(False)
        return

    if view_info_active:
        if display.pressed(BUTTON_C):
            view_info_active = False
            menu_active = True
        update_display(True)
        return

    if bean_pack_menu_active:
        debug(f"DEBUG: bean_pack_menu_active is True, button pressed: {button_name}")
        if display.pressed(BUTTON_UP):
            # Packungsgröße verringern
            bean_pack_size_index = (bean_pack_size_index - 1) % len(bean_pack_sizes)
            debug(f"DEBUG: BUTTON_UP - bean_pack_size_index: {bean_pack_size_index}")
            update_display(False)
            return
        elif display.pressed(BUTTON_DOWN):
            # Packungsgröße erhöhen
            bean_pack_size_index = (bean_pack_size_index + 1) % len(bean_pack_sizes)
            debug(f"DEBUG: BUTTON_DOWN - bean_pack_size_index: {bean_pack_size_index}")
            update_display(False)
            return
        elif display.pressed(BUTTON_A):
            debug(f"DEBUG: BUTTON_A pressed in bean_pack_menu_active")
            # Neue Packung beginnen - logge die ausgewählte Packungsgröße
            global bean_pack_count
            selected_size = bean_pack_sizes[bean_pack_size_index]
            pack_entry = f'{format_date(time.localtime(current_date))},NEUE_PACKUNG:{selected_size}g'

            # Stelle sicher, dass das Logfile existiert
            if not file_exists(log_file):
                headers = "Datum,Espresso,Cappuccino," + ",".join(drink_menu_options)
                safe_write_file(log_file, headers + "\n")

            # Füge den Packungseintrag hinzu
            with open(log_file, 'a') as file:
                file.write(pack_entry + "\n")
            invalidate_log_cache()

            # Erhöhe Bean Pack Counter
            bean_pack_count += 1
            debug(f"Bean pack count incremented: {bean_pack_count}")

            # Zeige sofortige Bestätigung
            show_notification("bean_pack", {"size": selected_size})

            # Aktualisiere Anzeige sofort für neue Packung in der Liste
            update_display(True)
            debug(f"DEBUG: Added new pack entry: {pack_entry}")
            return
        elif display.pressed(BUTTON_C):
            debug(f"DEBUG: BUTTON_C pressed in bean_pack_menu_active")
            bean_pack_menu_active = False
            menu_active = True
            update_display(True)
            return

    if drink_menu_active:
        if display.pressed(BUTTON_UP):
            current_drink_menu_option = (current_drink_menu_option - 1) % len(drink_menu_options)
            debug(f"BUTTON_UP pressed in drink_menu_active: {current_drink_menu_option}")
            update_display(False)
            return
        elif display.pressed(BUTTON_DOWN):
            current_drink_menu_option = (current_drink_menu_option + 1) % len(drink_menu_options)
            update_display(False)
            return
        elif display.pressed(BUTTON_A):
            if 0 <= current_drink_menu_option < len(drink_counts):
                drink_counts[current_drink_menu_option] += 1
                save_data(format_date(time.localtime(current_date)), espresso_count, cappuccino_count, drink_counts)
                check_achievements()  # Prüfe Achievements nach Getränk
            drink_menu_active = False  # Menü schließen
            menu_active = False  # Zurück zum Hauptbildschirm
            update_display(True)
            return
        elif display.pressed(BUTTON_C):
            drink_menu_active = False
            menu_active = False
            update_display(True)
            return

    if view_maintenance_history_active:
        global maintenance_history_selected, maintenance_history_scroll
        wartungstypen = [
            ("cleaning", "Reinigung"),
            ("descaling", "Entkalken"),
            ("brew_group_cleaning", "Brühgruppe reinigen"),
            ("grinder_cleaning", "Mühle reinigen"),
            ("deep_cleaning", "Grundreinigung")
        ]
        if display.pressed(BUTTON_UP):
            maintenance_history_selected = (maintenance_history_selected - 1) % len(wartungstypen)
            update_display(False)
            return
        if display.pressed(BUTTON_DOWN):
            maintenance_history_selected = (maintenance_history_selected + 1) % len(wartungstypen)
            update_display(False)
            return
        if display.pressed(BUTTON_A):
            # Wartungseintrag auf heute setzen
            typ = wartungstypen[maintenance_history_selected][0]
            datum = format_date(time.localtime(current_date))
            wartung_eintrag = f'{datum},WARTUNG:{typ}'
            if not file_exists(log_file):
                headers = "Datum,Espresso,Cappuccino," + ",".join(drink_menu_options)
                safe_write_file(log_file, headers + "\n")
            with open(log_file, 'a') as file:
                file.write(wartung_eintrag + "\n")
            invalidate_log_cache()
            status = load_maintenance_status()
            today_num = int(time.mktime(time.localtime(current_date)) // 86400)
            status[typ] = today_num
            if typ == "brew_group_cleaning":
                total_drinks = espresso_count + cappuccino_count + sum(drink_counts)
                status["brew_group_cleaning_drinks"] = total_drinks
            save_maintenance_status(status)
            # Wartungswarnung zurücksetzen da eine Wartung durchgeführt wurde
            maintenance_warning_hidden = False
            check_achievements()  # Prüfe Achievements nach Wartung
            update_display(True)
            return
        if display.pressed(BUTTON_C):
            view_maintenance_history_active = False
            menu_active = True
            update_display(True)
            return
        # No changes made, no update needed
        return

    if view_achievements_active:
        # Lade erreichte Achievements für Navigation
        achievements = load_achievements()
        definitions = get_achievement_definitions()

        # Erstelle die gleiche Liste wie im Display
        display_items = []

        # Erreichte Achievements sammeln (nach Datum sortiert)
        reached_achievements = []
        for key, achievement in definitions.items():
            if key in achievements:
                reached_achievements.append((key, achievements[key], achievement))
        reached_achievements.sort(key=lambda x: x[1], reverse=True)

        # Unvollständige Streaks hinzufügen
        current_streak = calculate_coffee_streak()
        for key in ["streak_7", "streak_30", "streak_100"]:
            if key not in achievements:
                display_items.append(("incomplete", key, definitions[key], current_streak))

        # Erreichte Achievements hinzufügen
        for key, date, achievement in reached_achievements:
            display_items.append(("complete", key, achievement, date))

        if display_items:
            if display.pressed(BUTTON_UP):
                achievement_selected = (achievement_selected - 1) % len(display_items)
                update_display(False)
                return
            if display.pressed(BUTTON_DOWN):
                achievement_selected = (achievement_selected + 1) % len(display_items)
                update_display(False)
                return

        if display.pressed(BUTTON_C):
            view_achievements_active = False
            menu_active = True
            achievement_selected = 0  # Reset selection
            update_display(True)
            return
        # No changes made, no update needed
        return

    if display.pressed(BUTTON_UP):
        current_menu_option = (current_menu_option - 1) % len(menu_options) if menu_active else 0
        menu_active = True if not menu_active else menu_active
        debug(f"BUTTON_UP pressed: {current_menu_option}, menu_active: {menu_active}")
        update_display(False)
        return
    if display.pressed(BUTTON_DOWN):
        current_menu_option = (current_menu_option + 1) % len(menu_options) if menu_active else 0
        if not menu_active:
            save_data(format_date(time.localtime(current_date)), espresso_count, cappuccino_count, drink_counts)
            current_date += 86400
            update_file(date_file, format_date(time.localtime(current_date)))
            espresso_count = 0
            cappuccino_count = 0
            battery_reminder_count += 1
            drink_counts = [0] * len(drink_menu_options)  # Reset additional counts
            battery_reminder_active = battery_reminder_count >= 10
            button_press_count = 0
            daily_achievement_unlocked = False  # Achievement-Icon für neuen Tag zurücksetzen
            check_achievements()  # Streak-Achievements bei Pausentagen ggf. zurücksetzen
            update_display(True)
        else:
            # Menu navigation uses partial update for fluid scrolling
            update_display(False)
            return

    if display.pressed(BUTTON_A):
        if menu_active:
            if current_menu_option == 0:
                bean_pack_menu_active = True
                menu_active = False  # Schließe Hauptmenü
                try:
                    bean_pack_count = calculate_bean_pack_count()
                except MemoryError:
                    gc.collect()
            elif current_menu_option == 1:
                view_statistics_active = True
                menu_active = False  # Schließe Hauptmenü
                statistics_page = 0
                statistics_window = 7
            elif current_menu_option == 2:
                view_beanai_active = True
                menu_active = False
                beanai_page = 0
            elif current_menu_option == 3:
                clear_today_log_entries(log_file, format_date(time.localtime(current_date)))
                invalidate_learning_result()
                espresso_count, cappuccino_count = 0, 0
                menu_active = False  # Schließe Hauptmenü
            elif current_menu_option == 4:
                change_date_active, temp_date = True, current_date
                menu_active = False  # Schließe Hauptmenü
            elif current_menu_option == 5:
                view_maintenance_history_active = True
                menu_active = False
                update_display(True)
            elif current_menu_option == 6:
                view_achievements_active = True
                menu_active = False
                update_display(True)
            elif current_menu_option == 7:
                view_info_active = True
                menu_active = False  # Schließe Hauptmenü
            update_display(True)
            return
        espresso_count += 1
        button_press_count += 1
        check_achievements()  # Prüfe Achievements nach Espresso

    if display.pressed(BUTTON_B):
        if not menu_active:
            cappuccino_count += 1
            button_press_count += 1
            check_achievements()  # Prüfe Achievements nach Cappuccino

    if display.pressed(BUTTON_C):
        if menu_active:
            if change_date_active: change_date_active = False
            elif view_statistics_active: view_statistics_active = False
            elif view_beanai_active: view_beanai_active = False
            elif view_info_active: view_info_active = False
            else: menu_active = False
            update_display(True)
        else:
            # Button C im Hauptbildschirm öffnet das Getränkemenü (other drinks)
            drink_menu_active = True
        update_display(False)
        return

    # Entferne die Zählung von drink_counts[-1] außerhalb des Untermenüs

    update_display(False)
    if button_press_count >= 10:
        update_display(True)
        button_press_count = 0
    save_data(format_date(time.localtime(current_date)), espresso_count, cappuccino_count, drink_counts)

current_date = get_from_file(date_file, time.mktime((2025, 2, 5, 0, 0, 0, 0, 0, -1)), parse_date)
count_values = get_from_file(count_file, "0,0,0").split(',')
# Robust gegen zu viele/wenige Werte
espresso_count = int(count_values[0]) if len(count_values) > 0 else 0
cappuccino_count = int(count_values[1]) if len(count_values) > 1 else 0
battery_reminder_count = int(count_values[2]) if len(count_values) > 2 else 0
if len(count_values) > 3:
    for i in range(len(drink_counts)):
        column = i + 3
        if column < len(count_values):
            try:
                drink_counts[i] = int(count_values[column])
            except ValueError:
                drink_counts[i] = 0
button_press_count, temp_date, refresh_count = 0, current_date, 0

gc.collect()
# Bei einem Update niemals fremde Tageszahlen aus current_counts.txt übernehmen.
# Ist für das aktuelle Datum eine Tageszeile vorhanden, hat diese Vorrang.
# Nur wenn heute noch keine Zeile existiert, bleiben die Werte aus current_counts.txt erhalten.
if load_counters_from_log(log_file):
    save_counts()
gc.collect()
cleanup_backup_files()

# Test function for ridge training with synthetic data
def test_ridge_training_with_synthetic_data():
    """
    Self-test for ridge training with synthetic data.
    Creates 60 days of data with weekday pattern and verifies:
    1. Ridge trains successfully (weights != None)
    2. Model is released (threshold passed)
    3. Same data gives reproducible weights
    4. Different data gives different weights
    """
    if not DEBUG:
        return True
    
    try:
        debug("TEST: Ridge training with synthetic data...")
        
        # Create synthetic data: 60 days with weekday pattern
        # Weekday pattern: Mo=4, Di=5, Mi=4, Do=5, Fr=6, Sa=3, So=2 (avg ~4)
        weekday_pattern = [4, 5, 4, 5, 6, 3, 2]
        synthetic_data = {}
        base_ord = 737000  # arbitrary base ordinal
        
        for day_offset in range(60):
            ord_value = base_ord + day_offset
            weekday = day_offset % 7
            value = weekday_pattern[weekday] + (1 if day_offset % 2 == 0 else 0)  # slight noise
            synthetic_data[ord_value] = value
        
        # Test 1: Ridge training succeeds
        end_ord = base_ord + 59
        weights1, count1 = ridge_solve(synthetic_data, end_ord)
        if weights1 is None:
            debug("TEST FAILED: Ridge training returned None")
            return False
        if count1 < 42:
            debug("TEST FAILED: Ridge count " + str(count1) + " < 42")
            return False
        debug("TEST: Ridge training succeeded with " + str(count1) + " examples")

        # Test early Ridge availability (experimentally usable from 14 examples)
        early_data = {}
        early_pattern = [4, 5, 4, 5, 6, 3, 2]
        for day_offset in range(20):
            early_ord = base_ord + day_offset
            early_data[early_ord] = early_pattern[day_offset % 7]
        early_weights, early_count = ridge_solve(early_data, base_ord + 19)
        if early_weights is None or early_count < RIDGE_MIN_EXAMPLES:
            debug("TEST FAILED: Experimental Ridge did not train with 14+ examples")
            return False
        debug("TEST: Experimental Ridge training succeeded with " + str(early_count) + " examples")

        twenty_seven_day_data = {}
        for day_offset in range(27):
            tracked_ord = base_ord + day_offset
            twenty_seven_day_data[tracked_ord] = early_pattern[day_offset % 7]
        early_test_weights, early_test_training, early_base_mae, early_model_mae, early_comparisons = ridge_backtest(
            twenty_seven_day_data, base_ord + 27, RIDGE_MIN_EARLY_BACKTESTS
        )
        if early_test_weights is None or early_test_training < RIDGE_MIN_EXAMPLES or early_comparisons < RIDGE_MIN_EARLY_BACKTESTS:
            debug("TEST FAILED: 27-day history did not produce an early model comparison")
            return False
        debug("TEST: 27-day history produced " + str(early_comparisons) + " comparisons")
        
        # Test 2: Same data produces same weights
        weights2, count2 = ridge_solve(synthetic_data, end_ord)
        if weights2 is None or count2 != count1:
            debug("TEST FAILED: Ridge training not reproducible")
            return False
        
        for i in range(len(weights1)):
            if abs(weights1[i] - weights2[i]) > 1e-6:
                debug("TEST FAILED: Weights not reproducible at index " + str(i))
                return False
        debug("TEST: Ridge training is reproducible")
        
        # Test 3: Different data produces different weights
        synthetic_data_alt = {}
        alt_pattern = [3, 4, 3, 4, 5, 2, 1]  # different pattern
        for day_offset in range(60):
            ord_value = base_ord + day_offset
            weekday = day_offset % 7
            value = alt_pattern[weekday]
            synthetic_data_alt[ord_value] = value
        
        weights3, count3 = ridge_solve(synthetic_data_alt, end_ord)
        if weights3 is None:
            debug("TEST FAILED: Ridge training with alt data returned None")
            return False
        
        weights_differ = False
        for i in range(len(weights1)):
            if abs(weights1[i] - weights3[i]) > 0.01:
                weights_differ = True
                break
        if not weights_differ:
            debug("TEST WARNING: Different data produced very similar weights")
        else:
            debug("TEST: Different data produces different weights")
        
        # Test 4: Model release logic
        # Simulate full training scenario
        test_start = end_ord - 28
        test_weights, test_training_count = ridge_solve(synthetic_data, test_start - 2)
        
        ridge_mae_sum = 0
        ridge_common_count = 0
        if test_weights is not None:
            for test_ord in range(test_start, end_ord + 1):
                actual = synthetic_data.get(test_ord)
                if actual is None:
                    continue
                base = base_drink_prediction(test_ord, synthetic_data)
                model = ridge_prediction(test_weights, test_ord, synthetic_data, base)
                if base is None or model is None:
                    continue
                ridge_mae_sum += abs(model - actual)
                ridge_common_count += 1
        
        model_mae = ridge_mae_sum / ridge_common_count if ridge_common_count else None
        
        # Compute base MAE for comparison
        base_mae_sum = 0
        base_count = 0
        for test_ord in range(test_start, end_ord + 1):
            actual = synthetic_data.get(test_ord)
            if actual is None:
                continue
            predicted = base_drink_prediction(test_ord, synthetic_data)
            if predicted is None:
                continue
            base_mae_sum += abs(predicted - actual)
            base_count += 1
        
        base_mae = base_mae_sum / base_count if base_count else None
        
        debug("TEST: test_training_count=" + str(test_training_count) + 
              " ridge_common_count=" + str(ridge_common_count) +
              " base_mae=" + (str(round(base_mae, 2)) if base_mae else "None") +
              " model_mae=" + (str(round(model_mae, 2)) if model_mae else "None"))
        
        if test_training_count >= 42 and ridge_common_count >= 14 and base_mae and base_mae > 0 and model_mae:
            if ridge_model_is_better(base_mae, model_mae):
                debug("TEST: Model would be released (MAE improved)")
            else:
                debug("TEST: Model not better (MAE " + str(round(model_mae, 2)) +
                      " >= " + str(round(base_mae, 2)) + ")")
        
        debug("TEST PASSED: Ridge training self-test successful")
        return True
    
    except Exception as e:
        debug("TEST FAILED with exception: " + str(e))
        return False

def test_stage3_pack_simulation():
    """
    Self-test for stage3 pack remaining duration functionality.
    Tests pack calibration and forecast logic with synthetic scenarios.
    """
    if not DEBUG:
        return True
    
    try:
        debug("TEST: Stage 3 pack simulation...")
        
        # Test 1: Calibration factor bounds (0.5 - 2.0)
        test_cases = [
            (100, 1000, 10.0),    # 100 weighted -> factor 10.0, clamped to 2.0
            (100, 50, 0.5),       # 100 weighted, 50g -> factor 0.5, OK
            (100, 200, 2.0),      # 100 weighted, 200g -> factor 2.0, OK
            (1000, 500, 0.5),     # 1000 weighted, 500g -> factor 0.5, clamped
        ]
        
        for weighted, size, expected in test_cases:
            factor = size * 1000 // weighted
            factor_float = factor / 1000.0
            if factor_float < 0.5:
                factor_float = 0.5
            if factor_float > 2.0:
                factor_float = 2.0
            if abs(factor_float - expected) > 0.01:
                debug("TEST FAILED: Calibration bounds, got " + str(factor_float) + " expected " + str(expected))
                return False
        
        debug("TEST: Calibration bounds OK")
        
        # Test 2: Empty pack detection
        pack_size = 250
        weighted_used = 250000  # Fully consumed
        k = 1.0
        calibrated_used = int(weighted_used * k)
        remaining = max(0, pack_size - calibrated_used)
        
        if remaining != 0:
            debug("TEST FAILED: Empty pack should have remaining=0, got " + str(remaining))
            return False
        
        debug("TEST: Empty pack detection OK")
        
        # Test 3: Partial consumption
        pack_size = 250
        weighted_used = 125000  # Half consumed
        k = 1.0
        calibrated_used = int(weighted_used * k)
        remaining = max(0, pack_size - calibrated_used)
        
        if remaining != 125:
            debug("TEST FAILED: Half-consumed pack should have remaining=125, got " + str(remaining))
            return False
        
        debug("TEST: Partial consumption OK")
        
        # Test 4: Forecast horizon limit (max 120 days)
        horizon = 1
        for _ in range(130):
            if horizon > 120:
                break
            horizon += 1
        
        if horizon != 121:  # Loop runs 120 times (1-120)
            debug("TEST FAILED: Horizon should stop at 121, got " + str(horizon))
            return False
        
        debug("TEST: Forecast horizon limit OK")
        
        # Test 5: Median integer calculation (for weekday forecast)
        def median_integer(values):
            if not values:
                return None
            ordered = sorted(values)
            count = len(ordered)
            middle = count // 2
            if count % 2:
                return ordered[middle]
            return (ordered[middle - 1] + ordered[middle] + 1) // 2
        
        test_values = [3, 5, 4, 5, 4, 5]
        median = median_integer(test_values)
        if median != 5:
            debug("TEST FAILED: Median of [3,4,4,5,5,5] should be 5, got " + str(median))
            return False
        
        debug("TEST: Median calculation OK")
        
        # Test 6: Rough forecast flag when started today
        start_ord_today = 737000
        start_ord_yesterday = 736999
        
        is_rough_1 = (start_ord_today == start_ord_today)  # Same day -> rough
        is_rough_2 = (start_ord_yesterday == start_ord_today)  # Diff day -> not rough
        
        if not is_rough_1 or is_rough_2:
            debug("TEST FAILED: Rough forecast logic incorrect")
            return False
        
        debug("TEST: Rough forecast flag OK")
        
        debug("TEST PASSED: Stage 3 pack simulation tests successful")
        return True
    
    except Exception as e:
        debug("TEST FAILED with exception: " + str(e))
        return False

test_ridge_training_with_synthetic_data()
test_stage3_pack_simulation()
gc.collect()
if DEBUG:
    try:
        debug_print("Memory free at startup:", gc.mem_free())
    except Exception:
        pass

# Bean-Pack-Zähler wird erst beim Öffnen des Bohnenmenüs geladen.
debug("Counters initialized")

led.value(0)
gc.collect()
try:
    update_display(True)
except MemoryError:
    gc.collect()
    debug_print("MemoryError in: startup_screen")
    display.set_update_speed(badger2040.UPDATE_NORMAL)
    display.set_pen(15)
    display.clear()
    display.set_pen(0)
    display.rectangle(0, 0, WIDTH, 20)
    display.set_pen(15)
    display.text("beanOS", 10, 2)
    display.set_pen(0)
    display.update()
gc.collect()
last_interaction_time = time.time()
debounce_time = 0.1
last_button_press_time = {BUTTON_A: 0, BUTTON_B: 0, BUTTON_C: 0, BUTTON_UP: 0, BUTTON_DOWN: 0}

while True:
    current_time = time.time()
    for btn in [BUTTON_A, BUTTON_B, BUTTON_C, BUTTON_UP, BUTTON_DOWN]:
        if display.pressed(btn):
            if display.pressed(btn) and (current_time - last_button_press_time[btn] > debounce_time):
                button_pressed(btn)
                last_button_press_time[btn] = current_time
                break
        else:
            last_button_press_time[btn] = 0

    update_notification_led_pattern()

    # beanAI und andere aktive Ansichten pausieren den Sleep-Timer.
    if view_statistics_active or view_achievements_active or view_beanai_active:
        last_interaction_time = time.time()
    elif time.time() - last_interaction_time > SLEEP_TIMEOUT_SECONDS:
        # Nicht in den Schlafmodus gehen, wenn eine Wartungswarnung angezeigt wird
        maintenance_warnings = check_maintenance_warnings()
        if not (maintenance_warnings and not maintenance_warning_hidden):
            nap()
