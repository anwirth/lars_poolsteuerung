/*
 * Pool-Steuerung  (ESP32)
 *
 * Hardware:
 *   - 2x DS18B20 an GPIO4 (3-Draht-Modus, 4,7 kΩ Pull-up, 100 nF pro Sensor)
 *   - 1-Kanal Relais-Modul an GPIO16 (schaltet die Pumpe)
 *   - 1,3" OLED 128×64 SH1106 per I2C an GPIO21 (SDA) / GPIO22 (SCL)
 *   - 3 Taster: MENU=GPIO15, HOCH=GPIO18, RUNTER=GPIO19 (INPUT_PULLUP)
 *
 * WiFi-Konfiguration (kein Hardcode nötig):
 *   - Beim ersten Start öffnet das Gerät einen WLAN-Hotspot "Pool-Steuerung"
 *   - Mit Handy/Laptop verbinden → Konfigurationsseite öffnet sich automatisch
 *   - WLAN-Name und Passwort eingeben → Gerät verbindet sich und merkt es sich
 *   - WLAN neu konfigurieren: MENU beim Einschalten gedrückt halten
 *
 * Erstinbetriebnahme:
 *   Serial Monitor bei 115200 Baud öffnen. Sketch gibt OneWire-Adressen aus.
 *   Einen Sensor abziehen, um Pool- und Solar-Adresse zu unterscheiden.
 *   ADDR_POOL / ADDR_SOLAR unten eintragen und neu flashen.
 *
 * Bibliotheken (Bibliotheksverwalter):
 *   - OneWire
 *   - DallasTemperature
 *   - U8g2  (für SH1106 OLED)
 *   - WiFiManager  (von tzapu)
 */

#include <OneWire.h>
#include <DallasTemperature.h>
#include <U8g2lib.h>
#include <Preferences.h>
#include <WiFiManager.h>
#include <WebServer.h>

// ── Sensor-Adressen ───────────────────────────────────────────────────────────
// TODO: Nach dem ersten Flash aus dem Seriellen Monitor übernehmen
DeviceAddress ADDR_POOL  = { 0x28, 0xAB, 0x7F, 0x24, 0x00, 0x00, 0x00, 0xC6 };
DeviceAddress ADDR_SOLAR = { 0x28, 0x87, 0x2F, 0x24, 0x00, 0x00, 0x00, 0x98 };

// ── Pin-Belegung ──────────────────────────────────────────────────────────────
static const uint8_t ONE_WIRE_PIN = 4;
static const uint8_t RELAY_PIN    = 16;
static const uint8_t BTN_MENU     = 15;
static const uint8_t BTN_HOCH     = 18;
static const uint8_t BTN_RUNTER   = 19;

// ── Zeitkonstanten ────────────────────────────────────────────────────────────
static const unsigned long MESSINTERVALL_MS = 5000;
static const uint8_t       EDIT_TIMEOUT_S   = 10;
static const unsigned long DEBOUNCE_MS      = 10;
static const unsigned long LONG_PRESS_MS    = 1500;

// ── Pumpen-Betriebsart ────────────────────────────────────────────────────────
// Nach Stromausfall immer AUTO
enum PumpenModus { AUTO, HAND_EIN, HAND_AUS };
PumpenModus pumpenModus = AUTO;

// ── Schwellenwert-Grenzen ─────────────────────────────────────────────────────
static const float DELTA_SCHRITT    = 0.5f;
static const float DELTA_MIN        = 0.5f;
static const float DELTA_MAX        = 20.0f;
static const float TEMP_SCHRITT     = 0.5f;
static const float TEMP_MAX_MIN     = 20.0f;
static const float TEMP_MAX_MAX     = 40.0f;

static const float DEFAULT_EIN_DELTA   = 5.0f;
static const float DEFAULT_AUS_DELTA   = 2.0f;
static const float DEFAULT_MAX_POOL    = 28.0f;

// ── Globale Objekte ───────────────────────────────────────────────────────────
OneWire           oneWire(ONE_WIRE_PIN);
DallasTemperature sensors(&oneWire);

// SH1106 128×64, I2C, Full-Buffer-Modus (F), Hardware-I2C
// I2C-Adresse 0x3C (Standard). Falls leer bleibt → 0x3D versuchen.
U8G2_SH1106_128X64_NONAME_F_HW_I2C oled(U8G2_R0, U8X8_PIN_NONE);

Preferences prefs;
WebServer   server(80);

// ── Zustandsvariablen ─────────────────────────────────────────────────────────
float tempPool  = DEVICE_DISCONNECTED_C;
float tempSolar = DEVICE_DISCONNECTED_C;
bool  pumpeAn   = false;
String wifiIP   = "kein WiFi";

float einDelta;
float ausDelta;
float maxPoolTemp;

uint8_t       anzeigemodus   = 0;
unsigned long letzteMessungMs  = 0;
unsigned long letzterTasterMs  = 0;
bool          oledNeuzeichnen  = true;

// ── Taster ────────────────────────────────────────────────────────────────────
struct Taster {
  uint8_t       pin;
  bool          letzterZustand;
  unsigned long letzteAenderungMs;
  unsigned long drueckZeitMs;
  bool          langdruckGefeuert;
};
Taster btnMenu   = { BTN_MENU,   HIGH, 0, 0, false };
Taster btnHoch   = { BTN_HOCH,   HIGH, 0, 0, false };
Taster btnRunter = { BTN_RUNTER, HIGH, 0, 0, false };

// ── Einstellungen (NVS-Flash) ─────────────────────────────────────────────────
static void einstellungenLaden() {
  prefs.begin("pool", false);
  einDelta    = prefs.getFloat("einDelta",  DEFAULT_EIN_DELTA);
  ausDelta    = prefs.getFloat("ausDelta",  DEFAULT_AUS_DELTA);
  maxPoolTemp = prefs.getFloat("maxPool",   DEFAULT_MAX_POOL);
  prefs.end();
}

static void einstellungenSpeichern() {
  prefs.begin("pool", false);
  prefs.putFloat("einDelta",  einDelta);
  prefs.putFloat("ausDelta",  ausDelta);
  prefs.putFloat("maxPool",   maxPoolTemp);
  prefs.end();
}

// ── Taster-Entprellung ────────────────────────────────────────────────────────
static bool kurzgeklickt(Taster &t) {
  bool aktuell = digitalRead(t.pin);
  if (aktuell != t.letzterZustand && (millis() - t.letzteAenderungMs) > DEBOUNCE_MS) {
    t.letzteAenderungMs = millis();
    t.letzterZustand    = aktuell;
    if (aktuell == LOW) {
      t.drueckZeitMs      = millis();
      t.langdruckGefeuert = false;
    } else {
      return !t.langdruckGefeuert;
    }
  }
  return false;
}

static bool langgedrueckt(Taster &t) {
  if (!t.langdruckGefeuert &&
      t.letzterZustand == LOW &&
      (millis() - t.drueckZeitMs) >= LONG_PRESS_MS) {
    t.langdruckGefeuert = true;
    return true;
  }
  return false;
}

// ── Pumpen-Modus setzen ───────────────────────────────────────────────────────
static void pumpenModusSetzen(PumpenModus neuerModus) {
  pumpenModus = neuerModus;
  if (pumpenModus == HAND_EIN) {
    pumpeAn = true;
    digitalWrite(RELAY_PIN, HIGH);
  } else if (pumpenModus == HAND_AUS) {
    pumpeAn = false;
    digitalWrite(RELAY_PIN, LOW);
  }
  Serial.print(F("Betriebsart: "));
  Serial.println(pumpenModus == AUTO     ? F("AUTO")     :
                 pumpenModus == HAND_EIN ? F("HAND-EIN") : F("HAND-AUS"));
  oledNeuzeichnen = true;
}

// ── OLED-Ausgabe ──────────────────────────────────────────────────────────────
static void tempStr(float t, char *buf, uint8_t len) {
  if (t == DEVICE_DISCONNECTED_C) {
    strncpy(buf, " ERR", len);
  } else {
    dtostrf(t, 4, 1, buf);
  }
}

static void oledUpdate() {
  if (!oledNeuzeichnen) return;
  oledNeuzeichnen = false;

  oled.clearBuffer();
  oled.setFont(u8g2_font_7x14B_tf);

  if (anzeigemodus == 0) {
    char pool[8], solar[8];
    tempStr(tempPool,  pool,  sizeof(pool));
    tempStr(tempSolar, solar, sizeof(solar));

    char buf[22];

    // Zeilen 1–3: große Schrift
    snprintf(buf, sizeof(buf), "Pool: %s\xb0""C", pool);
    oled.drawStr(0, 14, buf);

    snprintf(buf, sizeof(buf), "Solar:%s\xb0""C", solar);
    oled.drawStr(0, 30, buf);

    if (tempPool != DEVICE_DISCONNECTED_C && tempSolar != DEVICE_DISCONNECTED_C) {
      float delta = tempSolar - tempPool;
      char deltaStr[8];
      dtostrf(delta, 5, 1, deltaStr);
      snprintf(buf, sizeof(buf), "\xd4T: %s\xb0""C", deltaStr);
    } else {
      strncpy(buf, "\xd4T:  ---", sizeof(buf));
    }
    oled.drawStr(0, 46, buf);

    // Trennlinie + zwei kleine Statuszeilen
    oled.drawHLine(0, 48, 128);
    oled.setFont(u8g2_font_5x8_tf);

    const char *modusStr = (pumpenModus == HAND_EIN) ? "H-EIN" :
                           (pumpenModus == HAND_AUS) ? "H-AUS" : "AUTO ";
    const char *relaisStr = pumpeAn ? "EIN" : "AUS";
    snprintf(buf, sizeof(buf), "%s  Pumpe:%s", modusStr, relaisStr);
    oled.drawStr(0, 56, buf);

    oled.drawStr(0, 63, wifiIP.c_str());

  } else {
    char buf[24];

    if (anzeigemodus == 3) {
      oled.drawStr(0, 14, "Max. Pooltemp:");
      oled.drawHLine(0, 17, 128);
      snprintf(buf, sizeof(buf), ">MAX: %4.1f\xb0""C", maxPoolTemp);
      oled.drawStr(0, 46, buf);
      oled.setFont(u8g2_font_5x8_tf);
      oled.drawStr(0, 63, "ab hier: Pumpe AUS");
    } else {
      oled.drawStr(0, 14, "Schwellen:");
      oled.drawHLine(0, 17, 128);

      char prefix1 = (anzeigemodus == 1) ? '>' : ' ';
      snprintf(buf, sizeof(buf), "%cEIN: %4.1f\xb0""C", prefix1, einDelta);
      oled.drawStr(0, 36, buf);

      char prefix2 = (anzeigemodus == 2) ? '>' : ' ';
      snprintf(buf, sizeof(buf), "%cAUS: %4.1f\xb0""C", prefix2, ausDelta);
      oled.drawStr(0, 56, buf);
    }
  }

  oled.sendBuffer();
}

// ── WiFiManager-Callbacks (OLED-Anzeige während Konfigurationsportal) ─────────
static WiFiManager wm;

static void wmPortalGestartet(WiFiManager *wm) {
  oled.clearBuffer();
  oled.setFont(u8g2_font_7x14B_tf);
  oled.drawStr(0, 14, "WLAN-Setup:");
  oled.drawHLine(0, 17, 128);
  oled.drawStr(0, 32, "Pool-Steuerung");
  oled.setFont(u8g2_font_6x10_tf);
  oled.drawStr(0, 46, "Mit Handy verbinden,");
  oled.drawStr(0, 58, "dann 192.168.4.1");
  oled.sendBuffer();
  Serial.println(F("WiFiManager: Konfigurationsportal gestartet"));
}

// ── Webserver-Handler ─────────────────────────────────────────────────────────
static void handleRoot() {
  char poolStr[8], solarStr[8];
  tempStr(tempPool,  poolStr,  sizeof(poolStr));
  tempStr(tempSolar, solarStr, sizeof(solarStr));

  String html;
  html.reserve(2800);
  html =
    "<!DOCTYPE html><html lang='de'><head>"
    "<meta charset='UTF-8'>"
    "<meta name='viewport' content='width=device-width,initial-scale=1'>"
    "<meta http-equiv='refresh' content='10'>"
    "<title>Pool-Steuerung</title>"
    "<style>"
    "body{font-family:sans-serif;max-width:440px;margin:2em auto;padding:0 1em;background:#f8f8f8}"
    "h1{font-size:1.4em;margin-bottom:.3em}"
    "h2{font-size:.85em;color:#888;margin:0 0 1em}"
    ".card{background:#fff;border-radius:10px;padding:1em 1.2em;margin:.7em 0;"
           "box-shadow:0 1px 4px #0001}"
    ".label{color:#888;font-size:.8em;margin-bottom:.2em}"
    ".val{font-size:1.7em;font-weight:700}"
    ".on{color:#1a7f37}.off{color:#cf222e}"
    ".row{display:flex;gap:.7em}"
    ".row .card{flex:1;text-align:center}"
    ".btns{display:flex;gap:.5em;flex-wrap:wrap;margin-top:.6em}"
    "a.btn,button.btn{flex:1;text-align:center;padding:.55em .5em;border-radius:7px;"
                     "text-decoration:none;font-size:.95em;color:#fff;background:#aaa;"
                     "border:none;cursor:pointer;transition:background .15s}"
    "a.btn.active,button.btn.active{background:#1a7f37}"
    "a.btn:hover,button.btn:hover{background:#555}"
    ".srow{display:flex;align-items:center;gap:.6em;margin:.4em 0}"
    ".srow span{color:#666;font-size:.9em;min-width:3em}"
    ".srow input{flex:1;font-size:1.1em;padding:.3em .5em;border:1px solid #ddd;"
                "border-radius:6px;text-align:right}"
    ".srow .unit{min-width:2em;color:#666}"
    ".sub{color:#aaa;font-size:.75em;margin-top:1.2em;text-align:center}"
    "</style></head><body>"
    "<h1>Pool-Steuerung</h1>"
    "<h2>ESP32 &mdash; Solarregelung</h2>"

    "<div class='row'>"
    "<div class='card'><div class='label'>Pool</div><div class='val'>";
  html += poolStr;
  html +=
    " &deg;C</div></div>"
    "<div class='card'><div class='label'>Solar</div><div class='val'>";
  html += solarStr;
  html += " &deg;C</div></div></div>";

  if (tempPool != DEVICE_DISCONNECTED_C && tempSolar != DEVICE_DISCONNECTED_C) {
    char deltaStr[8];
    dtostrf(tempSolar - tempPool, 4, 1, deltaStr);
    html += "<div class='card'><div class='label'>Temperaturdifferenz Solar &minus; Pool</div>"
            "<div class='val'>";
    html += deltaStr;
    html += " &deg;C</div></div>";
  }

  html += "<div class='card'><div class='label'>Pumpe (Relais)</div>"
          "<div class='val ";
  html += pumpeAn ? "on'>EIN" : "off'>AUS";
  html += "</div></div>";

  html += "<div class='card'><div class='label'>Betriebsart</div>"
          "<div class='btns'>"
          "<a class='btn";
  if (pumpenModus == AUTO)     html += " active";
  html += "' href='/set?modus=auto'>AUTO</a>"
          "<a class='btn";
  if (pumpenModus == HAND_EIN) html += " active";
  html += "' href='/set?modus=hand-ein'>HAND&nbsp;EIN</a>"
          "<a class='btn";
  if (pumpenModus == HAND_AUS) html += " active";
  html += "' href='/set?modus=hand-aus'>HAND&nbsp;AUS</a>"
          "</div></div>";

  // Schwellen-Formular
  html += "<div class='card'><div class='label'>Schwellen (Solar &minus; Pool)</div>"
          "<form method='post' action='/schwellen'>"
          "<div class='srow'>"
          "<span>EIN ab</span>"
          "<input type='number' name='ein' min='0.5' max='20' step='0.5' value='";
  html += String(einDelta, 1);
  html += "'><span class='unit'>&deg;C</span></div>"
          "<div class='srow'>"
          "<span>AUS ab</span>"
          "<input type='number' name='aus' min='0.5' max='20' step='0.5' value='";
  html += String(ausDelta, 1);
  html += "'><span class='unit'>&deg;C</span></div>"
          "<div class='srow'>"
          "<span>Max Pool</span>"
          "<input type='number' name='maxpool' min='20' max='40' step='0.5' value='";
  html += String(maxPoolTemp, 1);
  html += "'><span class='unit'>&deg;C</span></div>"
          "<div class='btns' style='margin-top:.7em'>"
          "<button type='submit' class='btn active'>Speichern</button>"
          "</div></form></div>";

  html += "<p class='sub'>Seite aktualisiert automatisch alle 10&nbsp;s.</p>"
          "</body></html>";

  server.send(200, "text/html; charset=utf-8", html);
}

static void handleSet() {
  if (server.hasArg("modus")) {
    String m = server.arg("modus");
    if      (m == "auto")     pumpenModusSetzen(AUTO);
    else if (m == "hand-ein") pumpenModusSetzen(HAND_EIN);
    else if (m == "hand-aus") pumpenModusSetzen(HAND_AUS);
  }
  server.sendHeader("Location", "/");
  server.send(302, "text/plain", "");
}

static void handleSchwellen() {
  if (server.hasArg("ein") && server.hasArg("aus")) {
    float neu_ein    = server.arg("ein").toFloat();
    float neu_aus    = server.arg("aus").toFloat();
    float neu_max    = server.hasArg("maxpool") ? server.arg("maxpool").toFloat() : maxPoolTemp;
    neu_ein = constrain(neu_ein, DELTA_MIN, DELTA_MAX);
    neu_aus = constrain(neu_aus, DELTA_MIN, DELTA_MAX);
    neu_max = constrain(neu_max, TEMP_MAX_MIN, TEMP_MAX_MAX);
    if (neu_aus >= neu_ein) neu_aus = neu_ein - DELTA_SCHRITT;
    einDelta    = neu_ein;
    ausDelta    = neu_aus;
    maxPoolTemp = neu_max;
    einstellungenSpeichern();
    oledNeuzeichnen = true;
    Serial.print(F("Schwellen via Web: EIN="));
    Serial.print(einDelta, 1);
    Serial.print(F(" AUS="));
    Serial.print(ausDelta, 1);
    Serial.print(F(" MAX-Pool="));
    Serial.println(maxPoolTemp, 1);
  }
  server.sendHeader("Location", "/");
  server.send(302, "text/plain", "");
}

static void handleApiStatus() {
  const char *modusStr = (pumpenModus == HAND_EIN) ? "HAND-EIN" :
                         (pumpenModus == HAND_AUS) ? "HAND-AUS" : "AUTO";
  String json = "{";
  if (tempPool != DEVICE_DISCONNECTED_C)
    json += "\"tempPool\":" + String(tempPool, 1) + ",";
  else
    json += "\"tempPool\":null,";
  if (tempSolar != DEVICE_DISCONNECTED_C)
    json += "\"tempSolar\":" + String(tempSolar, 1) + ",";
  else
    json += "\"tempSolar\":null,";
  if (tempPool != DEVICE_DISCONNECTED_C && tempSolar != DEVICE_DISCONNECTED_C)
    json += "\"delta\":" + String(tempSolar - tempPool, 1) + ",";
  else
    json += "\"delta\":null,";
  json += "\"pumpeAn\":" + String(pumpeAn ? "true" : "false") + ",";
  json += "\"modus\":\"" + String(modusStr) + "\",";
  json += "\"einDelta\":" + String(einDelta, 1) + ",";
  json += "\"ausDelta\":" + String(ausDelta, 1) + ",";
  json += "\"maxPoolTemp\":" + String(maxPoolTemp, 1);
  json += "}";
  server.send(200, "application/json", json);
}

// ── Sensor-Adress-Ausgabe (Erstinbetriebnahme) ────────────────────────────────
static void adresseAusgeben(DeviceAddress addr) {
  for (uint8_t i = 0; i < 8; i++) {
    if (addr[i] < 0x10) Serial.print('0');
    Serial.print(addr[i], HEX);
    if (i < 7) Serial.print(':');
  }
}

// ── Setup ─────────────────────────────────────────────────────────────────────
void setup() {
  Serial.begin(115200);

  pinMode(RELAY_PIN,  OUTPUT);
  digitalWrite(RELAY_PIN, LOW);

  pinMode(BTN_MENU,   INPUT_PULLUP);
  pinMode(BTN_HOCH,   INPUT_PULLUP);
  pinMode(BTN_RUNTER, INPUT_PULLUP);

  oled.begin();
  oled.clearBuffer();
  oled.setFont(u8g2_font_7x14B_tf);
  oled.drawStr(0, 20, "Pool-Steuerung");
  oled.drawStr(0, 40, "Starte...");
  oled.sendBuffer();

  einstellungenLaden();
  sensors.begin();

  Serial.println(F("=== Pool-Steuerung (ESP32) ==="));
  Serial.print(F("Sensoren gefunden: "));
  Serial.println(sensors.getDeviceCount());
  Serial.println(F("Gefundene Adressen:"));
  DeviceAddress tmp;
  for (uint8_t i = 0; i < sensors.getDeviceCount(); i++) {
    if (sensors.getAddress(tmp, i)) {
      Serial.print(F("  ["));
      Serial.print(i);
      Serial.print(F("] "));
      adresseAusgeben(tmp);
      Serial.println();
    }
  }
  Serial.print(F("EIN-Schwelle:  ")); Serial.print(einDelta, 1); Serial.println(F(" °C"));
  Serial.print(F("AUS-Schwelle:  ")); Serial.print(ausDelta, 1); Serial.println(F(" °C"));

  // ── WiFi über WiFiManager ────────────────────────────────────────────────
  // MENU beim Einschalten gedrückt halten → gespeicherte WLAN-Daten löschen
  if (digitalRead(BTN_MENU) == LOW) {
    oled.clearBuffer();
    oled.setFont(u8g2_font_7x14B_tf);
    oled.drawStr(0, 20, "WLAN-Reset...");
    oled.sendBuffer();
    wm.resetSettings();
    Serial.println(F("WiFi-Einstellungen gelöscht"));
    delay(1000);
  }

  wm.setAPCallback(wmPortalGestartet);
  wm.setConfigPortalTimeout(180);
  wm.setConnectTimeout(15);

  oled.clearBuffer();
  oled.setFont(u8g2_font_7x14B_tf);
  oled.drawStr(0, 20, "WiFi...");
  oled.sendBuffer();

  bool verbunden = false;
  String savedSSID = wm.getWiFiSSID();

  if (savedSSID.length() > 0) {
    // Zugangsdaten bekannt → direkt verbinden, kein Portal bei Fehler
    WiFi.begin(savedSSID.c_str(), wm.getWiFiPass().c_str());
    unsigned long wifiStart = millis();
    while (WiFi.status() != WL_CONNECTED && millis() - wifiStart < 15000) {
      delay(200);
    }
    verbunden = (WiFi.status() == WL_CONNECTED);
    if (!verbunden)
      Serial.println(F("WiFi: nicht erreichbar — laeuft offline"));
  } else {
    // Keine Zugangsdaten → Portal für Ersteinrichtung
    verbunden = wm.autoConnect("Pool-Steuerung");
  }

  oled.clearBuffer();
  oled.setFont(u8g2_font_7x14B_tf);
  if (verbunden) {
    wifiIP = WiFi.localIP().toString();
    Serial.print(F("IP-Adresse: "));
    Serial.println(wifiIP);
    oled.drawStr(0, 20, "WiFi OK");
    oled.drawStr(0, 40, wifiIP.c_str());
  } else {
    Serial.println(F("WiFi: keine Verbindung — läuft ohne WiFi"));
    oled.drawStr(0, 20, "Kein WiFi");
    oled.drawStr(0, 40, "offline");
  }
  oled.sendBuffer();

  server.on("/",           handleRoot);
  server.on("/set",        handleSet);
  server.on("/schwellen",  HTTP_POST, handleSchwellen);
  server.on("/api/status", handleApiStatus);
  server.begin();
  Serial.println(F("Webserver gestartet (Port 80)"));

  delay(2000);
  oledNeuzeichnen = true;
}

// ── Hauptschleife ─────────────────────────────────────────────────────────────
void loop() {
  server.handleClient();

  unsigned long now = millis();

  // ── MENU lang: Pumpen-Betriebsart wechseln (AUTO → HAND-EIN → HAND-AUS → …)
  if (langgedrueckt(btnMenu)) {
    PumpenModus neu = (pumpenModus == AUTO)    ? HAND_EIN :
                      (pumpenModus == HAND_EIN) ? HAND_AUS : AUTO;
    pumpenModusSetzen(neu);
  }

  // ── MENU kurz: Schwellen-Edit-Modus weiterschalten ───────────────────────
  if (kurzgeklickt(btnMenu)) {
    letzterTasterMs = now;
    anzeigemodus    = (anzeigemodus + 1) % 4;
    if (anzeigemodus == 0) einstellungenSpeichern();
    oledNeuzeichnen = true;
  }

  // ── HOCH / RUNTER: Schwellenwert anpassen (nur im Edit-Modus) ────────────
  if (anzeigemodus != 0) {
    if (anzeigemodus == 3) {
      // Max-Pool-Temp editieren
      if (kurzgeklickt(btnHoch)) {
        letzterTasterMs = now;
        maxPoolTemp = min(maxPoolTemp + TEMP_SCHRITT, TEMP_MAX_MAX);
        oledNeuzeichnen = true;
      }
      if (kurzgeklickt(btnRunter)) {
        letzterTasterMs = now;
        maxPoolTemp = max(maxPoolTemp - TEMP_SCHRITT, TEMP_MAX_MIN);
        oledNeuzeichnen = true;
      }
    } else {
      float *ziel = (anzeigemodus == 1) ? &einDelta : &ausDelta;

      if (kurzgeklickt(btnHoch)) {
        letzterTasterMs = now;
        *ziel = min(*ziel + DELTA_SCHRITT, DELTA_MAX);
        oledNeuzeichnen = true;
      }
      if (kurzgeklickt(btnRunter)) {
        letzterTasterMs = now;
        *ziel = max(*ziel - DELTA_SCHRITT, DELTA_MIN);
        oledNeuzeichnen = true;
      }

      if (ausDelta >= einDelta) {
        if (anzeigemodus == 1) einDelta = ausDelta + DELTA_SCHRITT;
        else                    ausDelta = einDelta - DELTA_SCHRITT;
        oledNeuzeichnen = true;
      }
    }

    if ((unsigned long)(now - letzterTasterMs) / 1000 >= EDIT_TIMEOUT_S) {
      anzeigemodus = 0;
      einstellungenSpeichern();
      oledNeuzeichnen = true;
    }
  }

  // ── Temperaturmessung + Pumpensteuerung ──────────────────────────────────
  if (now - letzteMessungMs >= MESSINTERVALL_MS) {
    letzteMessungMs = now;

    sensors.requestTemperatures();
    tempPool  = sensors.getTempC(ADDR_POOL);
    tempSolar = sensors.getTempC(ADDR_SOLAR);

    bool sensoren_ok = (tempPool  != DEVICE_DISCONNECTED_C &&
                        tempSolar != DEVICE_DISCONNECTED_C);

    if (sensoren_ok && pumpenModus == AUTO) {
      float delta = tempSolar - tempPool;
      bool poolZuWarm = (tempPool >= maxPoolTemp);
      if (pumpeAn && (delta < ausDelta || poolZuWarm)) {
        pumpeAn = false;
        digitalWrite(RELAY_PIN, LOW);
      } else if (!pumpeAn && delta >= einDelta && !poolZuWarm) {
        pumpeAn = true;
        digitalWrite(RELAY_PIN, HIGH);
      }
    }

    if (sensoren_ok) {
      Serial.print(F("Pool:"));   Serial.print(tempPool,  1);
      Serial.print(F(" Solar:")); Serial.print(tempSolar, 1);
      Serial.print(F(" Delta:")); Serial.print(tempSolar - tempPool, 1);
    } else {
      Serial.print(F("Pool:"));   Serial.print(tempPool  == DEVICE_DISCONNECTED_C ? F("ERR") : F("ok"));
      Serial.print(F(" Solar:")); Serial.print(tempSolar == DEVICE_DISCONNECTED_C ? F("ERR") : F("ok"));
    }
    Serial.print(F(" Pumpe:"));    Serial.print(pumpeAn ? F("EIN") : F("AUS"));
    Serial.print(F(" Modus:"));    Serial.print(pumpenModus == AUTO     ? F("AUTO")     :
                                                pumpenModus == HAND_EIN ? F("HAND-EIN") : F("HAND-AUS"));
    Serial.print(F(" EIN-Schw:")); Serial.print(einDelta, 1);
    Serial.print(F(" AUS-Schw:")); Serial.print(ausDelta, 1);
    Serial.print(F(" MAX-Pool:")); Serial.println(maxPoolTemp, 1);

    if (anzeigemodus == 0) oledNeuzeichnen = true;
  }

  oledUpdate();
}
