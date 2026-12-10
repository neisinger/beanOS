#!/usr/bin/env python3

import gc
gc.collect()

import badger2040

try:
    display = badger2040.Badger2040()
    display.set_update_speed(badger2040.UPDATE_TURBO)
    display.set_font("bitmap8")
    display.set_pen(15)
    display.clear()

    boot_drawn = False
    boot_paths = (
        "/images/bootscreen_296x128.bin",
        "images/bootscreen_296x128.bin",
        "/images/pixelart/bootscreen_296x128.bin",
        "images/pixelart/bootscreen_296x128.bin",
    )
    try:
        boot_file = None
        for boot_path in boot_paths:
            try:
                boot_file = open(boot_path, "rb")
                break
            except Exception:
                pass
        if boot_file is None:
            raise OSError
        with boot_file as boot_file:
            for row in range(128):
                row_bytes = boot_file.read(37)
                if len(row_bytes) < 37:
                    break
                run_start = None
                for col in range(296):
                    byte = row_bytes[col // 8]
                    bit_idx = 7 - (col % 8)
                    if (byte >> bit_idx) & 1:
                        if run_start is None:
                            run_start = col
                    elif run_start is not None:
                        display.rectangle(run_start, row, col - run_start, 1)
                        run_start = None
                if run_start is not None:
                    display.rectangle(run_start, row, 296 - run_start, 1)
            else:
                boot_drawn = True
    except Exception:
        boot_drawn = False

    if not boot_drawn:
        display.set_pen(0)
        display.text("beanOS", 74, 35, scale=3)
        display.text("beanOS laedt", 96, 78, scale=1)

        version_text = "v5.0.0"
        display.rectangle(218, 104, 78, 24)
        display.set_pen(15)
        display.text(version_text, 296 - display.measure_text(version_text, 1) - 6, 112, scale=1)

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
