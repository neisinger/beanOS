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
    display.text("beanOS", 74, 35, scale=3)
    display.text("beanOS laedt", 96, 78, scale=1)
    display.text("v2.7.0", 124, 104, scale=1)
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
