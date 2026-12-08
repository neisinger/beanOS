#!/usr/bin/env python3
"""Generate beanOS README screen renders at 296x128 pixels."""

from pathlib import Path
import base64
import io

from PIL import Image

OUT = Path(__file__).resolve().parents[1] / "images"
ROOT = OUT.parent
OUT.mkdir(parents=True, exist_ok=True)


def esc(text):
    return str(text).replace("&", "&amp;").replace("<", "&lt;").replace(">", "&gt;")


def text(x, y, value, scale=1, white=False, anchor="start"):
    size = {1: 8, 2: 14, 3: 20}.get(scale, 8)
    fill = "white" if white else "black"
    return f'<text x="{x}" y="{y}" font-family="monospace" font-size="{size}" fill="{fill}" text-anchor="{anchor}">{esc(value)}</text>'


def rect(x, y, w, h, black=True):
    fill = "black" if black else "white"
    return f'<rect x="{x}" y="{y}" width="{w}" height="{h}" fill="{fill}"/>\n'


def title(name, date="07.12.2026", bean_ai=False):
    parts = '<rect width="296" height="128" fill="white"/>\n'
    parts += rect(0, 0, 296, 20)
    parts += text(10, 14, "beanAI" if bean_ai else name, 1, True)
    parts += text(290 - len(date) * 5, 14, date, 1, True)
    parts += '<rect x="0" y="20" width="296" height="108" fill="white"/>\n'
    return parts


def box(x, y, w, h, label, scale=1):
    parts = rect(x, y, w, h)
    parts += rect(x + 1, y + 1, w - 2, h - 2, False)
    parts += text(x + 6, y + 13, label, scale)
    return parts


def decode_bin(path):
    image = Image.new("1", (296, 128), 1)
    data = path.read_bytes()
    if len(data) < 4736:
        return None
    pixels = image.load()
    for row in range(128):
        row_offset = row * 37
        row_bytes = data[row_offset:row_offset + 37]
        for col in range(296):
            byte = row_bytes[col // 8]
            bit = (byte >> (7 - (col % 8))) & 1
            pixels[col, row] = 0 if bit else 1
    return image.convert("RGB")


def png_data_uri(image):
    buffer = io.BytesIO()
    image.save(buffer, format="PNG")
    encoded = base64.b64encode(buffer.getvalue()).decode("ascii")
    return "data:image/png;base64," + encoded


def save(name, body):
    asset_map = {
        "achievement_notification.svg": OUT / "achievement_296x128.bin",
        "bean_pack_notification.svg": OUT / "bean_pack_296x128.bin",
        "maintenance_warning.svg": OUT / "maintenance_296x128.bin",
        "achievements_menu.svg": OUT / "achievement_296x128.bin",
        "achievements_menu_scroll2.svg": OUT / "achievement_296x128.bin",
        "bean_pack_menu.svg": OUT / "bean_pack_296x128.bin",
        "bean_pack_menu_scroll2.svg": OUT / "bean_pack_296x128.bin",
        "maintenance_menu.svg": OUT / "maintenance_296x128.bin",
        "maintenance_menu_scroll2.svg": OUT / "maintenance_296x128.bin",
    }

    asset = asset_map.get(name)
    background = None
    if name == "main_screen.svg":
        source = OUT / "pixelart" / "Badger Screen main.png"
        if source.exists():
            background = Image.open(source).convert("RGB")
    elif asset:
        if asset.exists():
            background = decode_bin(asset)

    if background is not None:
        body = body.replace('<rect width="296" height="128" fill="white"/>\n', "", 1)

    svg = '<?xml version="1.0" encoding="UTF-8"?>\n'
    svg += '<svg width="296" height="128" viewBox="0 0 296 128" xmlns="http://www.w3.org/2000/svg" xmlns:xlink="http://www.w3.org/1999/xlink">\n'
    if background is not None:
        svg += '<image width="296" height="128" xlink:href="' + png_data_uri(background) + '"/>\n'
    svg += body
    svg += '</svg>\n'
    (OUT / name).write_text(svg, encoding="utf-8")


# Main screen
body = title("beanOS")
body += rect(29, 58, 90, 60)
body += rect(30, 59, 88, 58, False)
body += text(74, 91, "3", 3, False, "middle")
body += text(74, 104, "ESPRESSO", 1, False, "middle")
body += rect(103, 58, 90, 60)
body += rect(104, 59, 88, 58, False)
body += text(148, 91, "2", 3, False, "middle")
body += text(148, 104, "CAPPUCCINO", 1, False, "middle")
body += rect(177, 58, 90, 60)
body += rect(178, 59, 88, 58, False)
body += text(222, 91, "1", 3, False, "middle")
body += text(222, 104, "ANDERE", 1, False, "middle")
save("main_screen.svg", body)

# Main menu
body = title("Menü")
body += rect(5, 26, 286, 30)
body += rect(7, 28, 282, 26, False)
body += text(12, 46, "Bohnen", 2)
body += rect(15, 58, 266, 1)
body += text(12, 76, "Statistik-Matrix", 2)
body += rect(15, 88, 266, 1)
body += text(12, 106, "beanAI Konsole", 2)
save("main_menu.svg", body)

body = title("Menü")
body += text(12, 42, "beanAI Konsole", 2)
body += rect(15, 48, 266, 1)
body += rect(5, 56, 286, 30)
body += rect(7, 58, 282, 26, False)
body += text(12, 76, "Tag reset", 2)
body += rect(15, 88, 266, 1)
body += text(12, 106, "Datum ändern", 2)
save("main_menu_scroll2.svg", body)

body = title("Menü")
body += text(12, 42, "Tag reset", 2)
body += rect(15, 48, 266, 1)
body += text(12, 72, "Datum ändern", 2)
body += rect(15, 78, 266, 1)
body += rect(5, 86, 286, 30)
body += rect(7, 88, 282, 26, False)
body += text(12, 106, "Wartungshistorie", 2)
save("main_menu_scroll3.svg", body)

# Drink menu
body = title("Bohnen")
for y, name, count in [(26, "Lungo", "x2"), (52, "Iced Latte", "x1"), (78, "Affogato", "x0"), (104, "Shakerato", "x1")]:
    body += text(12, y + 16, name, 2)
    body += text(284 - len(count) * 8, y + 16, count, 2)
    if y < 104:
        body += rect(15, y + 24, 266, 1)
body = body.replace(text(12, 42, "Lungo", 2), rect(5, 24, 286, 26) + rect(7, 26, 282, 22, False) + text(12, 42, "Lungo", 2))
save("drink_menu.svg", body)

body = title("Bohnen")
body += text(12, 42, "Affogato", 2)
body += rect(15, 48, 266, 1)
body += rect(5, 50, 286, 26)
body += rect(7, 52, 282, 22, False)
body += text(12, 68, "Shakerato", 2)
body += rect(15, 78, 266, 1)
body += text(12, 94, "Espresso Tonic", 2)
body += rect(15, 104, 266, 1)
body += text(12, 120, "Other", 2)
save("drink_menu_scroll2.svg", body)

# Bean pack menu
body = title("Bohnen Tracking")
for i, (y, size) in enumerate([(24, "125g"), (41, "200g"), (58, "250g"), (75, "500g"), (92, "750g")]):
    body += text(12, y + 15, size, 2)
body += rect(5, 107, 80, 18)
body += rect(6, 108, 78, 16, False)
body += text(12, 122, "1000g", 2)
body += text(95, 42, "Packungen: 4", 2)
body += text(95, 68, "1000g 02.12.2026", 1)
body += text(95, 88, "750g 18.11.2026", 1)
save("bean_pack_menu.svg", body)

body = title("Bohnen Tracking")
body += rect(5, 22, 80, 18)
body += rect(6, 23, 78, 16, False)
body += text(12, 37, "125g", 2)
for y, size in [(41, "200g"), (58, "250g"), (75, "500g"), (92, "750g")]:
    body += text(12, y + 15, size, 2)
body += text(12, 122, "1000g", 2)
body += text(95, 42, "Packungen: 4", 2)
body += text(95, 68, "1000g 02.12.2026", 1)
save("bean_pack_menu_scroll2.svg", body)

# Statistics and beanAI pages
body = title("Getränke")
body += text(8, 34, "7 Tage", 1)
body += text(8, 54, "ca. 2,4 Getränke/Tag", 2)
body += text(8, 72, "1 von 7 Tagen ohne Kaffee", 1)
body += text(8, 92, "Espresso: 9 (1,3/Tag)", 1)
body += text(8, 112, "Cappuccino: 6 (0,9/Tag)", 1)
save("statistics_view.svg", body)

body = title("Wochentage")
body += text(8, 34, "2,0 max", 1)
values = [12, 18, 16, 22, 15, 10, 20]
day_names = ["Mo", "Di", "Mi", "Do", "Fr", "Sa", "So"]
for i, value in enumerate(values):
    x = 8 + i * 40
    h = value * 2
    body += rect(x, 100 - h, 24, h)
    body += text(x + 4, 118, day_names[i], 1)
save("weekday_statistics.svg", body)

body = title("Bohnen")
body += text(8, 38, "Bohnen/Jahr:", 1)
body += text(8, 58, "ca. 2,1 kg", 2)
body += text(8, 76, "ca. 12,8 g/Getraenk (3 Pack.)", 1)
body += text(8, 94, "Packung ca. 42 Tage", 1)
body += text(8, 112, "Packung seit 02.12.", 1)
save("bean_statistics_view.svg", body)

body = title("beanAI", bean_ai=True)
body += text(8, 38, "STATUS // SIGNAL", 2)
body += text(8, 58, "Profil: Aussagekraeftig", 1)
body += text(8, 76, "Pipeline: Modell", 1)
body += text(8, 92, "LEVEL 4", 2)
body += rect(8, 88, 280, 10)
body += rect(9, 89, 238, 8, False)
body += rect(9, 89, 238, 8)
body += rect(9, 89, 238, 8, False)
body += text(8, 116, "78% Signalstaerke", 1)
save("beanai_status.svg", body)

body = title("beanAI", bean_ai=True)
body += text(8, 40, "FORECAST // T+1", 2)
body += text(8, 62, "Morgen: 08.12.2026 Di", 1)
body += text(8, 90, "2 Kaffees", 3)
body += text(8, 104, "Engine: Modell", 1)
body += text(8, 116, "MAE B:1,4 M:1,1 T:21", 1)
save("beanai_prediction.svg", body)

body = title("beanAI", bean_ai=True)
body += text(8, 40, "DATA MATRIX", 2)
body += text(8, 62, "84 Tage erfasst", 1)
body += text(8, 86, "Kaffeetage: 68", 1)
body += text(8, 102, "Wochentage: 7/7", 1)
body += text(8, 116, "Ridge-Beispiele: 52/42", 1)
save("beanai_data.svg", body)

# Achievements
body = title("Achievements")
body += rect(5, 26, 286, 30)
body += rect(7, 28, 282, 26, False)
body += text(12, 44, "[ ] Consistency Expert", 2)
body += text(12, 68, "[ ] Consistency Master", 2)
body += text(12, 92, "[ ] Consistency Guru", 2)
body += text(12, 116, "Fortschritt", 1)
save("achievements_menu.svg", body)

body = title("Achievements")
body += text(12, 42, "[ ] Coffee Starter", 2)
body += rect(15, 48, 266, 1)
body += rect(5, 56, 286, 30)
body += rect(7, 58, 282, 26, False)
body += text(12, 76, "Coffee Fan", 2)
body += rect(15, 88, 266, 1)
body += text(12, 106, "Coffee Lover", 2)
save("achievements_menu_scroll2.svg", body)

# Maintenance history
body = title("Wartungshistorie")
body += rect(5, 24, 286, 24)
body += rect(7, 26, 282, 20, False)
body += text(12, 40, "Reinigung", 2)
body += text(12, 64, "Entkalken", 2)
body += text(12, 88, "Brühgruppe reinigen", 2)
body += text(12, 112, "Mühle reinigen", 2)
save("maintenance_menu.svg", body)

body = title("Wartungshistorie")
body += text(12, 40, "Reinigung", 2)
body += rect(15, 48, 266, 1)
body += text(12, 64, "Entkalken", 2)
body += rect(15, 72, 266, 1)
body += rect(5, 76, 286, 24)
body += rect(7, 78, 282, 20, False)
body += text(12, 92, "Brühgruppe reinigen", 2)
body += text(12, 116, "Mühle reinigen", 2)
save("maintenance_menu_scroll2.svg", body)

# Date and info
body = title("Datum ändern")
body += text(148, 82, "07.12.2026", 3, False, "middle")
body += text(10, 116, "UP/DOWN: Datum  A: Übernehmen  C: Abbrechen", 1)
save("date_change_screen.svg", body)

body = title("Information")
body += text(12, 44, "beanOS v3.1.1", 2)
body += text(12, 64, "Entwickelt von:", 1)
body += text(120, 64, "Joao Neisinger", 1)
body += text(12, 82, "Lizenz:", 1)
body += text(120, 82, "GNU GPLv3", 1)
body += text(12, 100, "Hardware:", 1)
body += text(120, 100, "Badger2040", 1)
body += text(284 - len("C: Zurück") * 5, 116, "C: Zurück", 1)
save("information_screen.svg", body)

# Notifications
body = '<rect width="296" height="128" fill="white"/>\n'
body += rect(4, 4, 188, 120)
body += rect(6, 6, 184, 116, False)
body += text(96, 34, "!! ACHIEVEMENT !!", 2, False, "middle")
body += text(96, 88, "Coffee Fan", 2, False, "middle")
body += text(18, 116, "OK", 1)
save("achievement_notification.svg", body)

body = '<rect width="296" height="128" fill="white"/>\n'
body += rect(4, 4, 188, 120)
body += rect(6, 6, 184, 116, False)
body += text(96, 34, "!! WARTUNG FÄLLIG !!", 2, False, "middle")
body += text(96, 70, "Maschine entkalken", 2, False, "middle")
body += text(18, 116, "Erledigt", 1)
body += text(278 - len("Verstecken") * 5, 116, "Verstecken", 1)
save("maintenance_warning.svg", body)

body = '<rect width="296" height="128" fill="white"/>\n'
body += rect(4, 4, 188, 120)
body += rect(6, 6, 184, 116, False)
body += text(96, 44, "Neue Packung", 2, False, "middle")
body += text(96, 64, "gestartet!", 2, False, "middle")
body += text(96, 94, "1000g Bohnen", 2, False, "middle")
body += text(18, 116, "OK", 1)
save("bean_pack_notification.svg", body)

print("Generated beanOS screen renders in", OUT)
