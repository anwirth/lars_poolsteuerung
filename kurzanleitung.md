# Pool-Steuerung — Kurzanleitung

Die Pool-Steuerung regelt automatisch die Solarpumpe eines Schwimmbads. Sie misst die Wassertemperatur im Pool und am Solarkollektor und schaltet die Pumpe ein, sobald die Sonne genug Energie liefert. Alle Einstellungen lassen sich über die drei Tasten am Gerät oder bequem per Smartphone über die eingebaute Webseite ändern. Optional kann das Gerät in Home Assistant eingebunden werden.

---

## Tasten

| Taste | Kurz drücken | Lang halten (1,5 Sek.) | Beim Einschalten halten |
|-------|-------------|------------------------|------------------------|
| **MENU** | Schwellen-Edit öffnen / weiterschalten | Betriebsart wechseln | WLAN-Daten löschen → neu einrichten |
| **HOCH** | Schwellenwert um 0,5 °C erhöhen | — | — |
| **RUNTER** | Schwellenwert um 0,5 °C verringern | — | — |

---

## Automatikbetrieb (Normalbetrieb)

Das OLED-Display zeigt Temperaturen, Differenz, Pumpenstatus und IP-Adresse:

```
Pool: 23.5°C
Solar:35.2°C
ΔT:  +11.7°C
──────────────────
AUTO  Pumpe:EIN
192.168.178.42
```

Die IP-Adresse ist dauerhaft in der untersten Zeile sichtbar — so weißt du jederzeit, unter welcher Adresse die Webseite erreichbar ist.

Die Pumpe schaltet sich **automatisch ein**, wenn die Solartemperatur die Pooltemperatur um die EIN-Schwelle übersteigt, und **aus**, sobald der Unterschied unter die AUS-Schwelle fällt.

**Beispiel mit Werkseinstellungen (EIN: 5 °C / AUS: 2 °C):**
- Pool: 24 °C, Solar: 29 °C → Differenz 5 °C → **Pumpe EIN**
- Pool: 25 °C, Solar: 27 °C → Differenz 2 °C → **Pumpe AUS**

---

## Schwellen einstellen

1. **MENU kurz drücken** → EIN-Schwelle wird markiert:
   ```
   Schwellen:
   ──────────────
   >EIN:  5.0°C
    AUS:  2.0°C
   ```
2. Mit **HOCH / RUNTER** den Wert anpassen (Schritte: 0,5 °C, Bereich: 0,5–20 °C)
3. **MENU kurz drücken** → AUS-Schwelle wird markiert:
   ```
   Schwellen:
   ──────────────
    EIN:  5.0°C
   >AUS:  2.0°C
   ```
4. Mit **HOCH / RUNTER** den Wert anpassen
5. **MENU kurz drücken** → zurück zum Normalbetrieb, Werte werden gespeichert

> Die Einstellungen bleiben auch nach einem Stromausfall erhalten (ESP32 NVS-Flash).
>
> Die AUS-Schwelle wird automatisch kleiner als die EIN-Schwelle gehalten.
>
> Ohne Tastendruck kehrt das Gerät nach **10 Sekunden** selbständig in den Normalbetrieb zurück und speichert die Werte.

---

## Manueller Betrieb (Wartung)

**MENU 1,5 Sekunden halten** — schaltet durch drei Betriebsarten:

```
AUTO  →  HAND-EIN  →  HAND-AUS  →  AUTO  → ...
```

| Anzeige | Bedeutung |
|---------|-----------|
| `AUTO   Pumpe:EIN/AUS` | Automatikbetrieb, temperaturgesteuert |
| `H-EIN  Pumpe:EIN` | Pumpe dauerhaft **ein**, unabhängig von Temperaturen |
| `H-AUS  Pumpe:AUS` | Pumpe dauerhaft **aus**, unabhängig von Temperaturen |

> Nach einem Stromausfall startet das Gerät immer im **Automatikbetrieb**.

---

## WLAN einrichten (einmalig)

Beim ersten Start — oder nach einem WLAN-Reset — öffnet das Gerät einen eigenen Hotspot:

1. Mit Handy oder Laptop mit dem WLAN **"Pool-Steuerung"** verbinden (kein Passwort)
2. Die Konfigurationsseite öffnet sich automatisch (sonst Browser → `192.168.4.1`)
3. **Configure WiFi** antippen → eigenes WLAN auswählen → Passwort eingeben → Speichern
4. Das Gerät verbindet sich, zeigt die IP-Adresse auf dem Display und startet normal

Ab sofort verbindet es sich bei jedem Start automatisch. Die Zugangsdaten bleiben auch nach Stromausfall gespeichert.

**WLAN-Daten ändern** (z. B. nach Router-Tausch):  
Gerät einschalten und dabei **MENU gedrückt halten** → gespeicherte Daten werden gelöscht → Setup-Hotspot startet erneut.

---

## Webseite

Die IP-Adresse steht dauerhaft in der untersten Zeile des Displays.

**Webseite im Browser aufrufen:** `http://<IP-Adresse>/`

![Webseite der Pool-Steuerung](webseite_screenshot.png)

Die Seite zeigt:
- Pool- und Solar-Temperatur sowie Differenz (ΔT)
- Relais-Zustand (EIN / AUS)
- Aktive Betriebsart
- EIN- und AUS-Schwelle (editierbar)

Über die drei Schaltflächen **AUTO / HAND EIN / HAND AUS** lässt sich die Pumpe vom Handy oder PC aus steuern.

**Schwellen über die Webseite ändern:**  
Im Abschnitt *Schwellen* die gewünschten Werte eintragen und **Speichern** drücken. Die Änderung wird sofort übernommen und dauerhaft gespeichert — genau wie über die Tasten.

Die Seite aktualisiert sich automatisch alle 10 Sekunden.

---

## Home Assistant

Die Pool-Steuerung lässt sich über die eingebaute JSON-Schnittstelle in Home Assistant einbinden. Du bekommst damit alle Messwerte als Entitäten — für Automationen, Verlaufsdiagramme und Dashboards.

### Voraussetzungen

- Home Assistant läuft im selben Netzwerk wie die Pool-Steuerung
- IP-Adresse der Pool-Steuerung (steht dauerhaft auf dem Display)
- Zugriff auf die HA-Konfigurationsdatei `configuration.yaml`

### Schritt 1 — Sensoren einrichten

In `configuration.yaml` eintragen (IP-Adresse anpassen):

```yaml
rest:
  - resource: http://192.168.x.x/api/status
    scan_interval: 15
    sensor:
      - name: "Pool Temperatur"
        value_template: "{{ value_json.tempPool }}"
        unit_of_measurement: "°C"
        device_class: temperature
      - name: "Solar Temperatur"
        value_template: "{{ value_json.tempSolar }}"
        unit_of_measurement: "°C"
        device_class: temperature
      - name: "Pool Delta T"
        value_template: "{{ value_json.delta }}"
        unit_of_measurement: "°C"
      - name: "Pool Pumpe"
        value_template: "{{ 'EIN' if value_json.pumpeAn else 'AUS' }}"
      - name: "Pool Modus"
        value_template: "{{ value_json.modus }}"
      - name: "Pool EIN-Schwelle"
        value_template: "{{ value_json.einDelta }}"
        unit_of_measurement: "°C"
      - name: "Pool AUS-Schwelle"
        value_template: "{{ value_json.ausDelta }}"
        unit_of_measurement: "°C"
```

### Schritt 2 — HA neu starten

Nach dem Speichern: **Einstellungen → System → Neu starten**. Die Sensoren erscheinen danach unter *Einstellungen → Geräte & Dienste → Entitäten*.

### Schritt 3 — Dashboard-Karte (Beispiel)

Unter *Übersicht → Dashboard bearbeiten → Karte hinzufügen → Manuell*:

```yaml
type: entities
title: Pool-Steuerung
entities:
  - entity: sensor.pool_temperatur
    name: Pool
  - entity: sensor.solar_temperatur
    name: Solar
  - entity: sensor.pool_delta_t
    name: Differenz ΔT
  - entity: sensor.pool_pumpe
    name: Pumpe
  - entity: sensor.pool_modus
    name: Betriebsart
```

### Automation-Beispiel

Benachrichtigung wenn die Pumpe bei starker Sonneneinstrahlung nicht läuft:

```yaml
automation:
  - alias: "Pool – Pumpe läuft nicht trotz hohem Delta"
    trigger:
      - platform: numeric_state
        entity_id: sensor.pool_delta_t
        above: 8
        for: "00:10:00"
    condition:
      - condition: state
        entity_id: sensor.pool_pumpe
        state: "AUS"
    action:
      - service: notify.mobile_app
        data:
          message: "Pool: ΔT > 8°C aber Pumpe läuft nicht!"
```

> Die Steuerung der Betriebsart (AUTO / HAND-EIN / HAND-AUS) direkt aus HA ist
> ebenfalls möglich — sprich mich an wenn du das einrichten möchtest.

---

## Fehlermeldungen

| Anzeige | Ursache | Abhilfe |
|---------|---------|---------|
| `Pool: ERR` | Pool-Sensor nicht erreichbar | Kabel und Steckverbindung prüfen |
| `Solar: ERR` | Solar-Sensor nicht erreichbar | Kabel und Steckverbindung prüfen |
| `Kein WiFi` beim Start | WLAN-Verbindung fehlgeschlagen | MENU beim Einschalten halten → WLAN neu einrichten |

Bei einem Sensor-Fehler bleibt die Pumpe aus (Sicherheitsverhalten).  
Ohne WiFi läuft die Steuerung normal weiter — nur die Webseite ist nicht erreichbar.

---

## Erstinbetriebnahme (Sensor-Adressen einrichten)

Dieser Schritt ist einmalig beim ersten Aufbau nötig.

1. ESP32 per USB-C an den Computer anschließen
2. Arduino IDE öffnen → **Seriellen Monitor** starten (**115200 Baud**)
3. Gerät neu starten (EN-Taste am ESP32) — der Monitor zeigt z. B.:
   ```
   Sensoren gefunden: 2
   Gefundene Adressen:
     [0] 28:FF:A1:B2:C3:D4:E5:F6
     [1] 28:FF:11:22:33:44:55:66
   ```
4. Einen Sensor abziehen, neu starten — der verbleibende Sensor zeigt welche Adresse zu Pool oder Solar gehört
5. Adressen in `ADDR_POOL` bzw. `ADDR_SOLAR` im Sketch eintragen und neu flashen

---

*Pool-Steuerung v2.0 — ESP32, DS18B20 (5 m), OLED 1,3" SH1106, WiFi-Webserver*
