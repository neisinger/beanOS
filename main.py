#!/usr/bin/env python3

import gc
gc.collect()

import badger2040

try:
    display = badger2040.Badger2040()
    display.set_update_speed(badger2040.UPDATE_NORMAL)
    display.set_font("bitmap8")
    display.set_pen(15)
    display.clear()
    display.set_pen(0)
    display.text("beanOS wird geladen", 20, 52, scale=2)
    display.update()
except Exception:
    pass

gc.collect()

try:
    import bean_app
except MemoryError:
    gc.collect()
    print("MemoryError beim Laden von bean_app")
except Exception as error:
    print("bean_app Fehler:", error)
