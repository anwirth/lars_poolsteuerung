#!/usr/bin/env python3
"""
Pool-Steuerung — KiCad 7 Projektgenerator
Erzeugt Schaltplan + Platinenlayout als Ausgangspunkt.

Verwendung:
    python3 generate_kicad.py

Danach in KiCad öffnen:
    Datei → Projekt öffnen → pcb/lars_poolsteuerung.kicad_pro
"""

import uuid, os

def u(): return str(uuid.uuid4())

OUT = "pcb"
NAME = "lars_poolsteuerung"
os.makedirs(OUT, exist_ok=True)

# ═══════════════════════════════════════════════════════════════════════════════
# Projektdatei
# ═══════════════════════════════════════════════════════════════════════════════
proj = """{
  "board": {"3dviewports": [], "design_settings": {}, "layer_presets": [], "viewports": []},
  "boards": [],
  "cvpcb": {"equivalence_files": []},
  "erc": {"erc_exclusions": [], "meta": {"version": 0}, "pin_map": [], "rule_severities": []},
  "libraries": {"pinned_footprint_libs": [], "pinned_symbol_libs": []},
  "meta": {"filename": "lars_poolsteuerung.kicad_pro", "version": 1},
  "net_settings": {
    "classes": [{"bus_width": 12, "clearance": 0.2, "diff_pair_gap": 0.25,
      "diff_pair_via_gap": 0.25, "diff_pair_width": 0.2, "line_style": 0,
      "microvia_diameter": 0.3, "microvia_drill": 0.1, "name": "Default",
      "pcb_color": "rgba(0,0,0,0)", "schematic_color": "rgba(0,0,0,0)",
      "track_width": 0.25, "via_diameter": 0.8, "via_drill": 0.4,
      "wire_width": 6, "bus_width": 12}],
    "meta": {"version": 2}, "net_colors": {}},
  "schematic": {
    "annotate_start_num": 0,
    "drawing": {"default_bus_thickness": 12.0, "default_junction_size": 40.0,
      "default_line_thickness": 6.0, "default_text_size": 50.0,
      "default_wire_thickness": 6.0, "field_names": []},
    "legacy_lib_dir": "", "legacy_lib_list": []},
  "sheets": [["", "Root"]],
  "text_variables": {}
}
"""
with open(f"{OUT}/{NAME}.kicad_pro", "w") as f:
    f.write(proj)
print("✓ Projektdatei")

# ═══════════════════════════════════════════════════════════════════════════════
# Hilfsfunktionen Schaltplan
# ═══════════════════════════════════════════════════════════════════════════════

def prop(name, val, x, y, rot=0, hide=False, justify="left"):
    effects = f'(font (size 1.27 1.27))'
    if justify:
        effects += f' (justify {justify})'
    if hide:
        effects += ' hide'
    return (f'    (property "{name}" "{val}" (at {x} {y} {rot})\n'
            f'      (uuid "{u()}")\n'
            f'      (effects {effects})\n'
            f'    )\n')

def connector(ref, value, fp, x, y, n):
    lib_id = f"Connector:Conn_01x{n:02d}_Pin"
    pins = "\n".join(f'    (pin "{i+1}" (uuid "{u()}"))' for i in range(n))
    px = x + 3.5
    py = y - (n * 2.54 / 2)
    return (f'  (symbol (lib_id "{lib_id}") (at {x} {y} 0) (unit 1)\n'
            f'    (in_bom yes) (on_board yes) (dnp no)\n'
            f'    (uuid "{u()}")\n'
            + prop("Reference", ref, px, py - 2.5, justify="left")
            + prop("Value", value, px, py, justify="left")
            + prop("Footprint", fp, x, y, hide=True, justify="")
            + prop("Datasheet", "~", x, y, hide=True, justify="")
            + pins + "\n"
            f'  )\n')

def power_sym(net, ref_num, x, y):
    lib_id = f"power:{net}"
    return (f'  (symbol (lib_id "{lib_id}") (at {x} {y} 0) (unit 1)\n'
            f'    (in_bom yes) (on_board yes) (dnp no)\n'
            f'    (uuid "{u()}")\n'
            + prop("Reference", f"#PWR{ref_num:02d}", x, y + 2, hide=True, justify="")
            + prop("Value", net, x, y - 2, justify="center")
            + prop("Footprint", "", x, y, hide=True, justify="")
            + prop("Datasheet", "", x, y, hide=True, justify="")
            + f'    (pin "1" (uuid "{u()}"))\n'
            f'  )\n')

def net_label(net, x, y, rot=0):
    justify = "right" if rot == 180 else "left"
    return (f'  (label "{net}" (at {x} {y} {rot})\n'
            f'    (effects (font (size 1.27 1.27)) (justify {justify}))\n'
            f'    (uuid "{u()}")\n'
            f'  )\n')

def wire(x1, y1, x2, y2):
    return (f'  (wire (pts (xy {x1} {y1}) (xy {x2} {y2}))\n'
            f'    (stroke (width 0) (type default))\n'
            f'    (uuid "{u()}")\n'
            f'  )\n')

def resistor(ref, val, fp, x, y):
    return (f'  (symbol (lib_id "Device:R") (at {x} {y} 0) (unit 1)\n'
            f'    (in_bom yes) (on_board yes) (dnp no)\n'
            f'    (uuid "{u()}")\n'
            + prop("Reference", ref, x + 1.8, y, 90, justify="center")
            + prop("Value", val, x - 1.8, y, 90, justify="center")
            + prop("Footprint", fp, x, y, hide=True, justify="")
            + prop("Datasheet", "~", x, y, hide=True, justify="")
            + f'    (pin "1" (uuid "{u()}"))\n'
            + f'    (pin "2" (uuid "{u()}"))\n'
            f'  )\n')

def capacitor(ref, val, fp, x, y):
    return (f'  (symbol (lib_id "Device:C") (at {x} {y} 0) (unit 1)\n'
            f'    (in_bom yes) (on_board yes) (dnp no)\n'
            f'    (uuid "{u()}")\n'
            + prop("Reference", ref, x + 1.8, y, 90, justify="center")
            + prop("Value", val, x - 1.8, y, 90, justify="center")
            + prop("Footprint", fp, x, y, hide=True, justify="")
            + prop("Datasheet", "~", x, y, hide=True, justify="")
            + f'    (pin "1" (uuid "{u()}"))\n'
            + f'    (pin "2" (uuid "{u()}"))\n'
            f'  )\n')

# ═══════════════════════════════════════════════════════════════════════════════
# Symbol-Bibliothek (eingebettet in Schaltplan)
# ═══════════════════════════════════════════════════════════════════════════════

def conn_sym_def(n):
    half = (n - 1) * 2.54 / 2
    pins_def = ""
    for i in range(n):
        py = half - i * 2.54
        pins_def += (f'      (pin passive line (at -5.08 {py:.3f} 0) (length 3.81)\n'
                     f'        (name "Pin_{i+1}" (effects (font (size 1.016 1.016))))\n'
                     f'        (number "{i+1}" (effects (font (size 1.016 1.016)))))\n')
    box_top  =  half + 1.016
    box_bot  = -(half + 1.016)
    return (f'  (symbol "Connector:Conn_01x{n:02d}_Pin"\n'
            f'    (pin_names (offset 1.016) hide) (in_bom yes) (on_board yes)\n'
            f'    (property "Reference" "J" (at 0 {half+2.54:.3f} 0)\n'
            f'      (effects (font (size 1.27 1.27)) (justify left)))\n'
            f'    (property "Value" "Conn_01x{n:02d}_Pin" (at 0 {-(half+2.54):.3f} 0)\n'
            f'      (effects (font (size 1.27 1.27)) (justify left)))\n'
            f'    (property "Footprint" "" (at 0 0 0)\n'
            f'      (effects (font (size 1.27 1.27)) hide))\n'
            f'    (property "Datasheet" "~" (at 0 0 0)\n'
            f'      (effects (font (size 1.27 1.27)) hide))\n'
            f'    (symbol "Conn_01x{n:02d}_Pin_1_1"\n'
            f'      (rectangle (start -1.27 {box_top:.3f}) (end 0 {box_bot:.3f})\n'
            f'        (stroke (width 0.12) (type default)) (fill (type pin_background)))\n'
            + pins_def +
            f'    )\n'
            f'  )\n')

LIB_SYMBOLS = ""
for n in [2, 3, 4, 15]:
    LIB_SYMBOLS += conn_sym_def(n)

LIB_SYMBOLS += r"""  (symbol "Device:R" (pin_names (offset 0) hide) (in_bom yes) (on_board yes)
    (property "Reference" "R" (at 1.905 0 90) (effects (font (size 1.27 1.27))))
    (property "Value" "R" (at -1.905 0 90) (effects (font (size 1.27 1.27))))
    (property "Footprint" "" (at 0 0 0) (effects (font (size 1.27 1.27)) hide))
    (property "Datasheet" "~" (at 0 0 0) (effects (font (size 1.27 1.27)) hide))
    (symbol "R_1_1"
      (rectangle (start -0.762 2.286) (end 0.762 -2.286)
        (stroke (width 0.254) (type default)) (fill (type none)))
      (pin passive line (at 0 3.81 270) (length 1.524)
        (name "~" (effects (font (size 1.016 1.016)))) (number "1" (effects (font (size 1.016 1.016)))))
      (pin passive line (at 0 -3.81 90) (length 1.524)
        (name "~" (effects (font (size 1.016 1.016)))) (number "2" (effects (font (size 1.016 1.016)))))
    )
  )
  (symbol "Device:C" (pin_names (offset 0.254) hide) (in_bom yes) (on_board yes)
    (property "Reference" "C" (at 1.905 0 90) (effects (font (size 1.27 1.27))))
    (property "Value" "C" (at -1.905 0 90) (effects (font (size 1.27 1.27))))
    (property "Footprint" "" (at 0 0 0) (effects (font (size 1.27 1.27)) hide))
    (property "Datasheet" "~" (at 0 0 0) (effects (font (size 1.27 1.27)) hide))
    (symbol "C_1_1"
      (polyline (pts (xy -1.778 -0.508) (xy 1.778 -0.508))
        (stroke (width 0.254) (type default)) (fill (type none)))
      (polyline (pts (xy -1.778 0.508) (xy 1.778 0.508))
        (stroke (width 0.254) (type default)) (fill (type none)))
      (pin passive line (at 0 3.81 270) (length 3.302)
        (name "~" (effects (font (size 1.016 1.016)))) (number "1" (effects (font (size 1.016 1.016)))))
      (pin passive line (at 0 -3.81 90) (length 3.302)
        (name "~" (effects (font (size 1.016 1.016)))) (number "2" (effects (font (size 1.016 1.016)))))
    )
  )
  (symbol "power:GND" (power) (pin_names (offset 0) hide) (in_bom yes) (on_board yes)
    (property "Reference" "#PWR" (at 0 -6.35 0) (effects (font (size 1.27 1.27)) hide))
    (property "Value" "GND" (at 0 -3.81 0) (effects (font (size 1.27 1.27))))
    (property "Footprint" "" (at 0 0 0) (effects (font (size 1.27 1.27)) hide))
    (property "Datasheet" "" (at 0 0 0) (effects (font (size 1.27 1.27)) hide))
    (symbol "GND_0_1"
      (polyline (pts (xy 0 0) (xy 0 -1.27)) (stroke (width 0) (type default)) (fill (type none)))
      (polyline (pts (xy 1.27 -1.27) (xy -1.27 -1.27)) (stroke (width 0) (type default)) (fill (type none)))
      (polyline (pts (xy 0.762 -1.905) (xy -0.762 -1.905)) (stroke (width 0) (type default)) (fill (type none)))
      (polyline (pts (xy 0.254 -2.54) (xy -0.254 -2.54)) (stroke (width 0) (type default)) (fill (type none)))
    )
    (symbol "GND_1_1"
      (pin power_in line (at 0 0 270) (length 0)
        (name "~" (effects (font (size 1.016 1.016)))) (number "1" (effects (font (size 1.016 1.016)))))
    )
  )
  (symbol "power:+5V" (power) (pin_names (offset 0) hide) (in_bom yes) (on_board yes)
    (property "Reference" "#PWR" (at 0 5.08 0) (effects (font (size 1.27 1.27)) hide))
    (property "Value" "+5V" (at 0 3.556 0) (effects (font (size 1.27 1.27))))
    (property "Footprint" "" (at 0 0 0) (effects (font (size 1.27 1.27)) hide))
    (property "Datasheet" "" (at 0 0 0) (effects (font (size 1.27 1.27)) hide))
    (symbol "+5V_0_1"
      (polyline (pts (xy -0.762 1.27) (xy 0 2.54)) (stroke (width 0) (type default)) (fill (type none)))
      (polyline (pts (xy 0 0) (xy 0 2.54)) (stroke (width 0) (type default)) (fill (type none)))
      (polyline (pts (xy 0 2.54) (xy 0.762 1.27)) (stroke (width 0) (type default)) (fill (type none)))
    )
    (symbol "+5V_1_1"
      (pin power_in line (at 0 0 90) (length 0)
        (name "~" (effects (font (size 1.016 1.016)))) (number "1" (effects (font (size 1.016 1.016)))))
    )
  )
  (symbol "power:+3.3V" (power) (pin_names (offset 0) hide) (in_bom yes) (on_board yes)
    (property "Reference" "#PWR" (at 0 5.08 0) (effects (font (size 1.27 1.27)) hide))
    (property "Value" "+3.3V" (at 0 3.556 0) (effects (font (size 1.27 1.27))))
    (property "Footprint" "" (at 0 0 0) (effects (font (size 1.27 1.27)) hide))
    (property "Datasheet" "" (at 0 0 0) (effects (font (size 1.27 1.27)) hide))
    (symbol "+3.3V_0_1"
      (polyline (pts (xy -0.762 1.27) (xy 0 2.54)) (stroke (width 0) (type default)) (fill (type none)))
      (polyline (pts (xy 0 0) (xy 0 2.54)) (stroke (width 0) (type default)) (fill (type none)))
      (polyline (pts (xy 0 2.54) (xy 0.762 1.27)) (stroke (width 0) (type default)) (fill (type none)))
    )
    (symbol "+3.3V_1_1"
      (pin power_in line (at 0 0 90) (length 0)
        (name "~" (effects (font (size 1.016 1.016)))) (number "1" (effects (font (size 1.016 1.016)))))
    )
  )
"""

# ═══════════════════════════════════════════════════════════════════════════════
# Schaltplan-Inhalt
# ═══════════════════════════════════════════════════════════════════════════════
FP_1x02 = "PinHeader_2.54mm:PinHeader_1x02_P2.54mm_Vertical"
FP_1x03 = "PinHeader_2.54mm:PinHeader_1x03_P2.54mm_Vertical"
FP_1x04 = "PinHeader_2.54mm:PinHeader_1x04_P2.54mm_Vertical"
FP_1x15 = "PinHeader_2.54mm:PinHeader_1x15_P2.54mm_Vertical"
FP_R    = "Resistor_THT:R_Axial_DIN0207_L6.3mm_D2.5mm_P10.16mm_Horizontal"
FP_C    = "Capacitor_THT:C_Disc_D5.0mm_W2.5mm_P5.00mm"

syms = ""

# J1: Spannungseingang 5V
syms += connector("J1", "Spannungseingang 5V", FP_1x02, 30, 40, 2)
syms += power_sym("+5V",   1, 25, 35)
syms += power_sym("GND",   2, 25, 47)
syms += wire(25, 35, 25, 37.27)
syms += wire(25, 47, 25, 42.73)

# J2: OLED (GND / +3.3V / SCL / SDA)
syms += connector("J2", "OLED SH1106 1.3zoll", FP_1x04, 175, 45, 4)
syms += power_sym("GND",   3, 168, 41.19)
syms += power_sym("+3.3V", 4, 168, 43.73)
syms += net_label("OLED_SCL", 168, 46.27, 180)
syms += net_label("OLED_SDA", 168, 48.81, 180)

# J3: Relais-Modul (+5V / GND / IN)
syms += connector("J3", "Relais-Modul", FP_1x03, 175, 70, 3)
syms += power_sym("+5V",   5, 168, 66.54)
syms += power_sym("GND",   6, 168, 69.08)
syms += net_label("RELAY_IN", 168, 71.62, 180)

# J4: DS18B20 Pool (+3.3V / DATA / GND)
syms += connector("J4", "DS18B20 Pool", FP_1x03, 175, 95, 3)
syms += power_sym("+3.3V", 7, 168, 91.54)
syms += net_label("ONEWIRE", 168, 94.08, 180)
syms += power_sym("GND",   8, 168, 96.62)

# J5: DS18B20 Solar (+3.3V / DATA / GND)
syms += connector("J5", "DS18B20 Solar", FP_1x03, 175, 118, 3)
syms += power_sym("+3.3V", 9,  168, 114.54)
syms += net_label("ONEWIRE", 168, 117.08, 180)
syms += power_sym("GND",  10, 168, 119.62)

# C1: 100nF Pool-Sensor
syms += capacitor("C1", "100n", FP_C, 155, 95)
syms += power_sym("+3.3V", 11, 155, 89)
syms += power_sym("GND",   12, 155, 101)
syms += wire(155, 91.51, 155, 91.19)
syms += wire(155, 98.81, 155, 99.5)

# C2: 100nF Solar-Sensor
syms += capacitor("C2", "100n", FP_C, 155, 118)
syms += power_sym("+3.3V", 13, 155, 112)
syms += power_sym("GND",   14, 155, 124)
syms += wire(155, 114.51, 155, 114.19)
syms += wire(155, 121.81, 155, 122.5)

# J6-J8: Taster
syms += connector("J6", "Taster MENU",   FP_1x02, 175, 140, 2)
syms += net_label("BTN_MENU",   168, 138.73, 180)
syms += power_sym("GND", 15, 168, 141.27)

syms += connector("J7", "Taster HOCH",   FP_1x02, 175, 155, 2)
syms += net_label("BTN_HOCH",   168, 153.73, 180)
syms += power_sym("GND", 16, 168, 156.27)

syms += connector("J8", "Taster RUNTER", FP_1x02, 175, 170, 2)
syms += net_label("BTN_RUNTER", 168, 168.73, 180)
syms += power_sym("GND", 17, 168, 171.27)

# R1: 4,7kΩ Pull-up (zwischen +3.3V und ONEWIRE)
syms += resistor("R1", "4k7", FP_R, 145, 94)
syms += power_sym("+3.3V", 18, 145, 87)
syms += net_label("ONEWIRE", 145, 100)
syms += wire(145, 89.51, 145, 90.19)
syms += wire(145, 97.81, 145, 98.81)

# J_EL / J_ER: ESP32-Modul (zwei 1×15 Buchsenleisten)
syms += connector("J_EL", "ESP32 links",   FP_1x15, 95,  110, 15)
syms += connector("J_ER", "ESP32 rechts",  FP_1x15, 115, 110, 15)

# Netz-Labels an den verwendeten ESP32-Pins (rechte Leiste, von oben)
# Pin 1=VIN, 2=GND, 3=IO22/SCL, 4=IO21/SDA, 5=IO19, 6=IO18, 9=IO16, 10=IO4, 13=IO15
er_y0 = 110 - 14 * 2.54 / 2
def ery(n): return er_y0 + (n - 1) * 2.54

syms += power_sym("+5V",      19, 108, ery(1))
syms += power_sym("GND",      20, 108, ery(2))
syms += net_label("OLED_SCL", 108, ery(3), 180)
syms += net_label("OLED_SDA", 108, ery(4), 180)
syms += net_label("BTN_RUNTER",108, ery(5), 180)
syms += net_label("BTN_HOCH", 108, ery(6), 180)
syms += net_label("RELAY_IN", 108, ery(9), 180)
syms += net_label("ONEWIRE",  108, ery(10), 180)
syms += net_label("BTN_MENU", 108, ery(13), 180)

# Linke Leiste: Pin 1 = 3V3, Pin 14 = GND
el_y0 = 110 - 14 * 2.54 / 2
syms += power_sym("+3.3V", 21, 88, el_y0)
syms += power_sym("GND",   22, 88, el_y0 + 13 * 2.54)

sch = (f'(kicad_sch (version 20230121) (generator "pool_gen")\n'
       f'  (paper "A3")\n'
       f'  (lib_symbols\n'
       f'{LIB_SYMBOLS}'
       f'  )\n'
       f'{syms}'
       f'  (sheet_instances\n'
       f'    (path "/" (page "1"))\n'
       f'  )\n'
       f')\n')

with open(f"{OUT}/{NAME}.kicad_sch", "w") as f:
    f.write(sch)
print("✓ Schaltplan")

# ═══════════════════════════════════════════════════════════════════════════════
# PCB-Layout
# ═══════════════════════════════════════════════════════════════════════════════
NETS = [
    (0, ""),
    (1, "GND"),
    (2, "+5V"),
    (3, "+3.3V"),
    (4, "ONEWIRE"),
    (5, "RELAY_IN"),
    (6, "OLED_SDA"),
    (7, "OLED_SCL"),
    (8, "BTN_MENU"),
    (9, "BTN_HOCH"),
    (10, "BTN_RUNTER"),
]
nets_str = "\n".join(f'  (net {n} "{name}")' for n, name in NETS)

def fp_text(kind, text, x, y, rot=0, layer="F.SilkS"):
    return (f'    (fp_text {kind} "{text}" (at {x} {y} {rot}) (layer "{layer}")\n'
            f'      (uuid "{u()}")\n'
            f'      (effects (font (size 1 1) (thickness 0.15))))\n')

def pad(num, shape, x, y, net_n=0, net_name="", first=False):
    s = "circle" if first else "oval"
    net_cl = f'\n      (net {net_n} "{net_name}")' if net_n else ""
    return (f'    (pad "{num}" thru_hole {s} (at {x:.3f} {y:.3f}) (size 1.7 1.7) (drill 1.0)\n'
            f'      (layers "*.Cu" "*.Mask"){net_cl}\n'
            f'      (uuid "{u()}"))\n')

def pinhdr(ref, val, fp_unused, x, y, n, net_map=None):
    """1×N Pinheader, vertikal, 2.54mm."""
    fp = f"PinHeader_2.54mm:PinHeader_1x{n:02d}_P2.54mm_Vertical"
    anchor = (n - 1) * 2.54 / 2
    pads = ""
    for i in range(n):
        nm = net_map[i] if net_map and i < len(net_map) else (0, "")
        pads += pad(i + 1, "oval", 0, i * 2.54, nm[0], nm[1], first=(i == 0))
    return (f'  (footprint "{fp}" (layer "F.Cu") (at {x} {y})\n'
            f'    (descr "") (tags "pin-header 2.54mm") (attr through_hole)\n'
            + fp_text("reference", ref, 2, -anchor - 2)
            + fp_text("value",     val, 2,  anchor + 2, layer="F.Fab")
            + pads
            + f'    (uuid "{u()}"))\n')

def resistor_fp(ref, val, x, y):
    fp = "Resistor_THT:R_Axial_DIN0207_L6.3mm_D2.5mm_P10.16mm_Horizontal"
    return (f'  (footprint "{fp}" (layer "F.Cu") (at {x} {y})\n'
            f'    (descr "") (tags "resistor") (attr through_hole)\n'
            + fp_text("reference", ref, 0, -3)
            + fp_text("value",     val, 0,  3, layer="F.Fab")
            + pad("1", "circle", -5.08, 0, 3, "+3.3V", first=True)
            + pad("2", "oval",    5.08, 0, 4, "ONEWIRE")
            + f'    (uuid "{u()}"))\n')

def cap_fp(ref, val, x, y):
    fp = "Capacitor_THT:C_Disc_D5.0mm_W2.5mm_P5.00mm"
    return (f'  (footprint "{fp}" (layer "F.Cu") (at {x} {y})\n'
            f'    (descr "") (tags "capacitor") (attr through_hole)\n'
            + fp_text("reference", ref, 0, -4)
            + fp_text("value",     val, 0,  4, layer="F.Fab")
            + pad("1", "circle", 0,    0, 3, "+3.3V", first=True)
            + pad("2", "oval",   5.08, 0, 1, "GND")
            + f'    (uuid "{u()}"))\n')

def esp32_fp(x, y):
    # ESP32 DevKit 30-pin: zwei 1x15 Buchsenleisten, 22.86mm (9x2.54mm) Mittenabstand
    ROW_SPACING = 22.86
    FP1 = "PinHeader_2.54mm:PinHeader_1x15_P2.54mm_Vertical"

    # Linke Leiste (Pins 1-15): 3V3, EN, IO36, IO39, IO34, IO35, IO32, IO33, IO25, IO26, IO27, IO14, IO12, GND, IO13
    l_nets = [(3,"+3.3V"),(0,""),(0,""),(0,""),(0,""),(0,""),(0,""),
              (0,""),(0,""),(0,""),(0,""),(0,""),(0,""),(1,"GND"),(0,"")]
    # Rechte Leiste (Pins 16-30): VIN, GND, SCL, SDA, IO19, IO18, IO5, IO17, IO16, IO4, IO0, IO2, IO15, SD1, CMD
    r_nets = [(2,"+5V"),(1,"GND"),(7,"OLED_SCL"),(6,"OLED_SDA"),(10,"BTN_RUNTER"),
              (9,"BTN_HOCH"),(0,""),(0,""),(5,"RELAY_IN"),(4,"ONEWIRE"),
              (0,""),(0,""),(8,"BTN_MENU"),(0,""),(0,"")]

    anchor = 14 * 2.54 / 2

    def row(ref_label, nets, rx, ry):
        pads = ""
        for i in range(15):
            nn, nm = nets[i]
            pads += pad(i + 1, "oval", 0, i * 2.54, nn, nm, first=(i == 0))
        return (f'  (footprint "{FP1}" (layer "F.Cu") (at {rx} {ry})\n'
                f'    (descr "ESP32 Buchsenleiste") (tags "esp32") (attr through_hole)\n'
                + fp_text("reference", ref_label, 2, -anchor - 2)
                + fp_text("value", "ESP32", 2, anchor + 2, layer="F.Fab")
                + pads
                + f'    (uuid "{u()}"))\n')

    return row("J_EL", l_nets, x, y) + row("J_ER", r_nets, x + ROW_SPACING, y)

fps = ""
# ESP32: linke Leiste bei x=8, rechte Leiste bei x=8+22.86=30.86
fps += esp32_fp(8, 12)
# J1: Spannungseingang links oben
fps += pinhdr("J1", "Eingang 5V",     FP_1x02,  2, 12, 2,
              [(2,"+5V"), (1,"GND")])
# Peripherie rechts neben ESP32 (ab x=58)
fps += pinhdr("J2", "OLED",           FP_1x04, 58,  8, 4,
              [(1,"GND"), (3,"+3.3V"), (7,"OLED_SCL"), (6,"OLED_SDA")])
fps += pinhdr("J3", "Relais-Modul",   FP_1x03, 68,  8, 3,
              [(2,"+5V"), (1,"GND"), (5,"RELAY_IN")])
fps += pinhdr("J4", "DS18B20 Pool",   FP_1x03, 78,  8, 3,
              [(3,"+3.3V"), (4,"ONEWIRE"), (1,"GND")])
fps += pinhdr("J5", "DS18B20 Solar",  FP_1x03, 88,  8, 3,
              [(3,"+3.3V"), (4,"ONEWIRE"), (1,"GND")])
fps += pinhdr("J6", "Taster MENU",    FP_1x02, 58, 30, 2,
              [(8,"BTN_MENU"), (1,"GND")])
fps += pinhdr("J7", "Taster HOCH",    FP_1x02, 68, 30, 2,
              [(9,"BTN_HOCH"), (1,"GND")])
fps += pinhdr("J8", "Taster RUNTER",  FP_1x02, 78, 30, 2,
              [(10,"BTN_RUNTER"), (1,"GND")])
# R1, C1, C2 zwischen ESP32 und Peripherie
fps += resistor_fp("R1", "4k7",  50, 55)
fps += cap_fp("C1", "100n",  62, 55)
fps += cap_fp("C2", "100n",  75, 55)

W, H = 100, 70
outline = (f'  (gr_rect (start 0 0) (end {W} {H})\n'
           f'    (stroke (width 0.05) (type solid)) (layer "Edge.Cuts")\n'
           f'    (uuid "{u()}"))\n')

pcb = (f'(kicad_pcb (version 20230121) (generator "pool_gen")\n'
       f'  (general (thickness 1.6))\n'
       f'  (paper "A4")\n'
       f'  (layers\n'
       f'    (0 "F.Cu" signal)\n'
       f'    (31 "B.Cu" signal)\n'
       f'    (36 "B.SilkS" user "B.SilkS")\n'
       f'    (37 "F.SilkS" user "F.SilkS")\n'
       f'    (38 "B.Mask" user "B.Mask")\n'
       f'    (39 "F.Mask" user "F.Mask")\n'
       f'    (44 "Edge.Cuts" user "Edge.Cuts")\n'
       f'    (49 "F.Fab" user "F.Fab")\n'
       f'  )\n'
       f'  (setup\n'
       f'    (pad_to_mask_clearance 0.1)\n'
       f'  )\n'
       f'{nets_str}\n'
       f'{fps}'
       f'{outline}'
       f')\n')

with open(f"{OUT}/{NAME}.kicad_pcb", "w") as f:
    f.write(pcb)
print("✓ PCB-Layout")

print()
print("Fertig! In KiCad oeffnen:")
print(f"  Datei -> Projekt oeffnen -> {OUT}/{NAME}.kicad_pro")
print()
print("Naechste Schritte:")
print("  1. Schaltplan pruefen")
print("  2. PCB -> Leiterbahnen routen")
