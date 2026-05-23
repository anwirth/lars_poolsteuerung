# Stückliste — Pool-Controller  (ESP32)

> **Bestellstatus:** Alle mit ✅ markierten Teile wurden bereits bestellt.
> Teile mit ⚠️ fehlen noch und müssen nachbestellt werden.

## Elektronik

| # | ✅/⚠️ | Bauteil | Beschreibung | Menge |
|---|------|---------|--------------|-------|
| 1 | ✅ | ESP32 Dev Module (30-Pin) | Binghe ESP-32-32D mit CH340, Typ-C **oder** GTIWUNG Breakout Board — beide funktionieren | 1 |
| 2 | ✅ | DS18B20 wasserdicht | Binghe 5 m Kabel — direkt verwendbar | 2 |
| 3 | ✅ | 1-Kanal Relais-Modul 5 V | GTIWUNG, Optokoppler-isoliert, ≥ 10 A / 250 V AC; VCC an 5 V, Trigger-Signal 3,3 V | 1 |
| 4 | ✅ | OLED 1,3" 128×64 SH1106 I2C | Binghe, weiß, I2C-Adresse 0x3C; läuft direkt an 3,3 V | 1 |
| 5 | ✅ | Taster 12 mm wasserdicht | GTIWUNG, SPST Momentschalter mit Drähten | 3 |
| 6 | ⚠️ | Widerstand 4,7 kΩ | 1/4 W, für OneWire-Pull-up der DS18B20 | 1 |
| 7 | ⚠️ | Kondensator 100 nF | Keramik, 50 V, Entkopplung an jedem Sensor | 2 |

> **⚠️ Noch zu bestellen:** Widerstand 4,7 kΩ und 2× 100 nF Kondensatoren.
> Kosten < 1 € — beim nächsten Baumarkt-/Conrad-/Reichelt-Besuch mitnehmen
> oder als kleines Sortiment bei Amazon/AZ-Delivery bestellen.

## Stromversorgung

| # | ✅/⚠️ | Bauteil | Beschreibung | Menge |
|---|------|---------|--------------|-------|
| 8 | ✅ | AC-DC Modul 220 V → 5 V | APKLVSR isoliertes Netzteilmodul; versorgt ESP32 (VIN) + Relais-Modul direkt | 1 |
| 9 | ✅ | Eurostecker-Kabel 150 cm | 2×0,75 mm², CEE 7/16, für 230-V-Eingang des AC-DC-Moduls | 1 |

> **Hinweis Stromversorgung:**
> Das AC-DC-Modul liefert 5 V direkt aus der Steckdose. Damit werden versorgt:
> - ESP32 VIN-Pin (5 V) → ESP32 regelt intern auf 3,3 V
> - Relais-Modul VCC (5 V)
> - OLED und DS18B20 bekommen 3,3 V vom ESP32-Ausgang
>
> ⚠️ Das Eurostecker-Kabel (2-polig, kein Schutzleiter) ist **nur** für das AC-DC-Modul
> (Steuerelektronik). Die Pumpe braucht eine ordentliche 3-adrige Zuleitung mit PE —
> diese muss von einer Elektrofachkraft angeschlossen werden.

## Gehäuse & Mechanik

| # | ✅/⚠️ | Bauteil | Beschreibung | Menge |
|---|------|---------|--------------|-------|
| 10 | ✅ | Kabelverschraubungen IP68 | Gorffy-Set PG7–PG19 — für Sensor- und 230-V-Kabel-Einführung | 1 Set |
| 11 | ⚠️ | Kunststoffgehäuse IP65 | mind. 150 × 100 × 60 mm, für Außeneinsatz | 1 |
| 12 | ⚠️ | Lochrasterplatine | 5 × 7 cm oder größer | 1 |
| 13 | ⚠️ | Schraubklemmen 2-polig | Für Sensoranschlüsse (Rastermaß 5,08 mm) | 3 |
| 14 | ⚠️ | Distanzbolzen M3 × 10 mm | Zum Befestigen des ESP32 im Gehäuse | 4 |

## Kabel & Verbindungen

| # | ✅/⚠️ | Bauteil | Beschreibung | Menge |
|---|------|---------|--------------|-------|
| 15 | ⚠️ | Sensorverlängerungskabel | 3-adriges Kabel 0,25–0,5 mm² — die DS18B20 haben bereits 5 m Kabel, ggf. reicht das | nach Bedarf |
| 16 | ⚠️ | Jumperkabel female-female | Für interne Verdrahtung ESP32 ↔ OLED, Relais, Taster | 1 Set (20 St.) |

## 230-V-Seite  *(Elektrofachkraft erforderlich)*

| # | ✅/⚠️ | Bauteil | Beschreibung | Menge |
|---|------|---------|--------------|-------|
| 17 | ⚠️ | NYM-J 3×1,5 mm² | Zuleitung vom Relais zur Pumpe (3-adrig mit PE!) | nach Bedarf |
| 18 | ⚠️ | Aderendhülsen-Sortiment | Für saubere 230-V-Kabelverbindungen | 1 |

## Werkzeug (falls nicht vorhanden)

| Werkzeug | Hinweis |
|----------|---------|
| Lötkolben + Lötzinn | Für Lochrasterplatine und Sensor-Kondensatoren |
| Seitenschneider + Abisolierwerkzeug | |
| Multimeter | Zum Prüfen der Verdrahtung vor dem Einschalten |
| USB-A-auf-Typ-C-Kabel | Zum Flashen des ESP32 (Binghe-Board hat Typ-C) |
| Bohrmaschine + Stufenbohrer | Für Gehäuseausschnitte (Taster, Kabelverschraubungen, OLED) |

---

## Was noch fehlt (Zusammenfassung)

| Artikel | Wo bekommen |
|---------|-------------|
| 1× Widerstand 4,7 kΩ | Conrad, Reichelt, Baumarkt, oder kleines Widerstandssortiment Amazon |
| 2× Kondensator 100 nF (Keramik) | Conrad, Reichelt, oder Kondensatorsortiment Amazon |
| Gehäuse IP65 mind. 150×100×60 mm | Baumarkt, Reichelt, Bürklin |
| Lochrasterplatine 5×7 cm | Conrad, Reichelt, Amazon |
| Jumperkabel female-female | AZ-Delivery, Amazon |
| NYM-J 3×1,5 mm² (Pumpen-Zuleitung) | Baumarkt — Anschluss durch Elektrofachkraft |
